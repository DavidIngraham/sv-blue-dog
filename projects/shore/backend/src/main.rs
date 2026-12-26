//! One station per persistent local volume. The HTTP listener is always loopback.
mod airtime;
mod assets;
mod auth;
mod data;
mod delivery;
mod fleet;
mod simulation;
mod storage;
mod tracks;

use axum::{
    Json, Router,
    body::Bytes,
    extract::{DefaultBodyLimit, State},
    http::{HeaderMap, HeaderValue, Method, StatusCode, Uri, header},
    middleware::{self, Next},
    response::{IntoResponse, Response},
    routing::any,
};
use blue_edge::sha256;
use rusqlite::{Connection, OptionalExtension, params};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{collections::HashMap, env, net::SocketAddr, path::PathBuf, sync::Arc, time::SystemTime};

type Result<T> = std::result::Result<T, Failure>;
#[derive(Debug)]
struct Failure(StatusCode, String);
impl IntoResponse for Failure {
    fn into_response(self) -> Response {
        (self.0, Json(json!({"error":self.1}))).into_response()
    }
}
impl From<rusqlite::Error> for Failure {
    fn from(e: rusqlite::Error) -> Self {
        match e.sqlite_error_code() {
            Some(rusqlite::ErrorCode::ConstraintViolation) => {
                conflict("conflicting record or unknown reference")
            }
            Some(rusqlite::ErrorCode::DatabaseBusy) => {
                Failure(StatusCode::SERVICE_UNAVAILABLE, "station busy".into())
            }
            _ => internal(),
        }
    }
}
fn bad(s: impl Into<String>) -> Failure {
    Failure(StatusCode::BAD_REQUEST, s.into())
}
fn conflict(s: &str) -> Failure {
    Failure(StatusCode::CONFLICT, s.into())
}
fn missing() -> Failure {
    Failure(StatusCode::NOT_FOUND, "resource unavailable".into())
}
fn denied() -> Failure {
    Failure(StatusCode::FORBIDDEN, "not authorized".into())
}
fn unauth() -> Failure {
    Failure(StatusCode::UNAUTHORIZED, "authentication required".into())
}
fn internal() -> Failure {
    Failure(StatusCode::INTERNAL_SERVER_ERROR, "station failure".into())
}
fn ok(v: Value) -> Result<Response> {
    Ok(Json(v).into_response())
}
#[cfg(test)]
static CHART_START: std::sync::OnceLock<std::time::Instant> = std::sync::OnceLock::new();

fn utc() -> i64 {
    #[cfg(test)]
    if let Some(t) = CHART_START.get() {
        return 1_800_000_000 + t.elapsed().as_secs() as i64;
    }
    SystemTime::now()
        .duration_since(SystemTime::UNIX_EPOCH)
        .expect("UTC clock")
        .as_secs() as i64
}
fn parse<'a, T: Deserialize<'a>>(raw: &'a [u8]) -> Result<T> {
    serde_json::from_slice(raw).map_err(|_| bad("invalid request body"))
}
fn value(text: &str) -> Result<Value> {
    serde_json::from_str(text).map_err(|_| internal())
}
fn number(s: &str) -> Result<i64> {
    s.parse::<i64>()
        .ok()
        .filter(|v| *v > 0)
        .ok_or_else(|| bad("invalid id"))
}
fn id(s: &str) -> Result<()> {
    if s.is_empty()
        || s.len() > 128
        || !s
            .bytes()
            .all(|c| c.is_ascii_alphanumeric() || b".-_:/".contains(&c))
    {
        return Err(bad("invalid identifier"));
    }
    Ok(())
}
fn header_text<'a>(h: &'a HeaderMap, k: &str) -> &'a str {
    h.get(k).and_then(|v| v.to_str().ok()).unwrap_or("")
}

struct App {
    home: PathBuf,
    web: PathBuf,
    cartridge: Option<PathBuf>,
    assets: assets::Roots,
    origin: String,
    demo: bool,
    http: bool,
    keys: storage::Keys,
    dummy: String,
    gate: Arc<tokio::sync::Semaphore>,
}
struct Request<'a> {
    app: &'a App,
    db: &'a Connection,
    headers: &'a HeaderMap,
    body: &'a [u8],
    method: &'a str,
    query: HashMap<String, String>,
    now: i64,
    delayed: std::cell::RefCell<Option<simulation::Confirmation>>,
}
impl Request<'_> {
    fn param(&self, k: &str) -> &str {
        self.query.get(k).map(|s| s.as_str()).unwrap_or("")
    }
    fn count(&self, k: &str, default: i64, max: i64) -> Result<i64> {
        if let Some(s) = self.query.get(k) {
            return s
                .parse()
                .ok()
                .filter(|n| (0..=max).contains(n))
                .ok_or_else(|| bad("invalid numeric parameter"));
        }
        Ok(default)
    }
    fn page(&self) -> Result<(i64, i64)> {
        let cursor = self.count("after", 0, i64::MAX)?;
        let size = self.count("limit", 100, 500)?;
        if size == 0 {
            return Err(bad("empty page"));
        }
        Ok((cursor, size))
    }
    fn audit(&self, actor: &str, action: &str, target: &str) -> Result<()> {
        self.db.execute(
            "INSERT INTO audit(utc,actor,action,target) VALUES(?,?,?,?)",
            params![self.now, actor, action, target],
        )?;
        Ok(())
    }
}

fn handle(
    app: &App,
    method: &str,
    uri: &Uri,
    headers: &HeaderMap,
    body: &[u8],
) -> Result<Response> {
    let path = uri.path().strip_prefix("/api/v1/").ok_or_else(missing)?;
    let parts = path.split('/').collect::<Vec<_>>();
    let path = parts.as_slice();
    let mutation = method != "GET";
    if mutation {
        let expected = if path == ["artifacts"] {
            "application/octet-stream"
        } else {
            "application/json"
        };
        if !body.is_empty()
            && header_text(headers, "content-type").split(';').next() != Some(expected)
        {
            return Err(bad("unsupported content type"));
        }
        if path != ["artifacts"] && body.len() > 1_048_576 {
            return Err(Failure(StatusCode::PAYLOAD_TOO_LARGE, "1 MiB limit".into()));
        }
    }
    let query =
        serde_urlencoded::from_str(uri.query().unwrap_or("")).map_err(|_| bad("invalid query"))?;
    let mut db = storage::open(&app.home)?;
    let tx = db.transaction_with_behavior(if mutation {
        rusqlite::TransactionBehavior::Immediate
    } else {
        rusqlite::TransactionBehavior::Deferred
    })?;
    let (demo, offset): (bool, i64) = tx.query_row(
        "SELECT demo,utc_offset FROM station WHERE id=1",
        [],
        |row| Ok((row.get(0)?, row.get(1)?)),
    )?;
    if demo != app.demo || (!demo && offset != 0) {
        return Err(internal());
    }
    let req = Request {
        app,
        db: &tx,
        method,
        query,
        headers,
        body,
        now: if demo {
            utc().checked_add(offset).ok_or_else(internal)?
        } else {
            utc()
        },
        delayed: Default::default(),
    };
    let reply = match (method, path) {
        ("GET", ["public", "science"]) => data::list(&req, None),
        ("GET", ["public", "tracks"]) => tracks::list(&req),
        ("GET", ["public", "changes"]) => fleet::changes(&req),
        ("POST", ["session"]) => auth::login(&req),
        (_, ["device", ..]) if app.demo => Err(missing()),
        (_, ["device", rest @ ..]) => delivery::device(&req, rest),
        (_, ["sim", ..]) if !app.demo => Err(missing()),
        (_, _) => {
            let who = auth::user(&req)?;
            match (method, path) {
                ("POST", ["fleet"]) => fleet::handle(&req, &who),
                ("GET", ["devices"]) if app.demo => {
                    who.require_admin()?;
                    ok(json!({"devices":[]}))
                }
                (_, ["devices", ..]) if app.demo => Err(missing()),
                ("GET", ["events"]) => data::list(&req, Some(&who)),
                ("PUT", ["events", n, "track"]) => tracks::review(&req, &who, number(n)?),
                ("PUT", ["events", n, "credit" | "publication"]) => {
                    data::review(&req, &who, number(n)?, path[2])
                }
                (_, ["tasks" | "artifacts", ..]) => delivery::manage(&req, &who, path),
                ("POST", ["sim", rest @ ..]) => simulation::simulate(&req, &who, rest),
                _ => auth::manage(&req, &who, path),
            }
        }
    }?;
    let delayed = req.delayed.into_inner();
    tx.commit()?;
    if let Some(m) = delayed {
        return m.confirm();
    }
    Ok(reply)
}
async fn dispatch(
    State(app): State<Arc<App>>,
    method: Method,
    uri: Uri,
    h: HeaderMap,
    body: Bytes,
) -> Result<Response> {
    let _permit = app
        .gate
        .clone()
        .try_acquire_owned()
        .map_err(|_| Failure(StatusCode::TOO_MANY_REQUESTS, "retry later".into()))?;
    tokio::task::spawn_blocking(move || {
        let _permit = _permit;
        handle(&app, method.as_str(), &uri, &h, &body)
    })
    .await
    .map_err(|_| internal())?
}

async fn asset(State(app): State<Arc<App>>, uri: Uri, method: Method) -> Result<Response> {
    if method != Method::GET {
        return Err(missing());
    }
    let path = uri.path();
    let path = match path {
        "/" | "/index.html" | "/ops/" => "ops/index.html",
        "/sim/" if app.demo => "sim/index.html",
        _ => path.strip_prefix('/').ok_or_else(missing)?,
    };
    if path.starts_with("sim/") && !app.demo {
        return Err(missing());
    }
    if path.starts_with("cesium/") || path.starts_with("brand/") || path.starts_with("geography/") {
        return assets::serve(&app.assets, path).await;
    }
    let (mime, data) = match path {
        "sim/engine.js" if app.demo => (
            "application/javascript",
            include_bytes!("../../../simulation/replay/engine.mjs").to_vec(),
        ),
        "sim/river.js" if app.demo => (
            "application/javascript",
            tokio::fs::read(
                app.cartridge
                    .as_ref()
                    .ok_or_else(missing)?
                    .with_file_name("river.js"),
            )
            .await
            .map_err(|_| missing())?,
        ),
        "sim/cartridge.json" if app.demo => (
            "application/json",
            tokio::fs::read(app.cartridge.as_ref().ok_or_else(missing)?)
                .await
                .map_err(|_| missing())?,
        ),
        _ => assets::web(&app, path).await?,
    };
    Ok(([(header::CONTENT_TYPE, mime)], data).into_response())
}

async fn guard(
    State(app): State<Arc<App>>,
    req: axum::extract::Request,
    next: Next,
) -> Result<Response> {
    let h = req.headers();
    let host = app.origin.split_once("://").ok_or_else(internal)?.1;
    if header_text(h, "host") != host
        || ((req.method() != Method::GET || req.uri().path().starts_with("/api/"))
            && ((h.contains_key("origin") && header_text(h, "origin") != app.origin)
                || matches!(header_text(h, "sec-fetch-site"), "cross-site" | "same-site")))
    {
        return Err(denied());
    }
    let cockpit = req.uri().path().starts_with("/ops/") || req.uri().path().starts_with("/sim/");
    let weather = if cockpit {
        " https://api.open-meteo.com"
    } else {
        ""
    };
    let wasm = app.assets.cesium.is_some() || (app.demo && cockpit);
    let embedded = app.demo && req.uri().path() == "/ops/";
    let frame_source = if app.demo && req.uri().path() == "/sim/" {
        "'self'"
    } else {
        "'none'"
    };
    let ancestors = if embedded { "'self'" } else { "'none'" };
    let published = req.uri().path().starts_with("/api/v1/public/");
    let mut response = next.run(req).await;
    let h = response.headers_mut();
    if published {
        h.insert(
            "x-blue-terrain",
            HeaderValue::from_static(if app.assets.terrain() { "1" } else { "0" }),
        );
    }
    h.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
    h.insert(
        "x-content-type-options",
        HeaderValue::from_static("nosniff"),
    );
    h.insert("referrer-policy", HeaderValue::from_static("no-referrer"));
    h.insert(
        "x-frame-options",
        HeaderValue::from_static(if embedded { "SAMEORIGIN" } else { "DENY" }),
    );
    h.insert("content-security-policy",HeaderValue::from_str(&format!("default-src 'self'; connect-src 'self'{weather}; script-src 'self' {}; style-src 'self' 'unsafe-inline'; worker-src 'self' blob:; img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; frame-src {frame_source}; frame-ancestors {ancestors}; form-action 'self'",if wasm{"'wasm-unsafe-eval'"}else{""})).map_err(|_|internal())?);
    Ok(response)
}

#[tokio::main]
async fn main() -> std::result::Result<(), Box<dyn std::error::Error>> {
    run(env::args().skip(1).collect()).await
}

/// Only a standalone test process may replay an inhibited VC1 exercise
/// during the archived chart interval. No offset is persisted. Normal field
/// authentication, key, mode and route checks run against a disposable home.
#[cfg(test)]
#[tokio::test]
#[ignore = "stdin-controlled disposable VC1 integration rehearsal"]
async fn chart_station() {
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Scratch {
        home: PathBuf,
        port: u16,
        web: PathBuf,
    }
    let mut line = String::new();
    std::io::stdin().read_line(&mut line).unwrap();
    let q: Scratch = serde_json::from_str(&line).unwrap();
    let home = q.home.canonicalize().unwrap();
    let temp = env::temp_dir().canonicalize().unwrap();
    assert!(home.starts_with(&temp) && home != temp && q.port != 0);
    CHART_START.set(std::time::Instant::now()).unwrap();
    run(vec![
        "serve".into(),
        "--data".into(),
        home.to_str().unwrap().into(),
        "--listen".into(),
        format!("127.0.0.1:{}", q.port),
        "--http-local".into(),
        "--web".into(),
        q.web.to_str().unwrap().into(),
    ])
    .await
    .unwrap();
}

async fn run(args: Vec<String>) -> std::result::Result<(), Box<dyn std::error::Error>> {
    let flag = |k: &str| args.iter().any(|x| x == k);
    let val = |k: &str| {
        args.windows(2)
            .find_map(|p| (p[0] == k).then_some(p[1].as_str()))
    };
    let demo = flag("--demo");
    if !demo
        && ["--demo-utc", "--demo-short-password", "--cartridge"]
            .iter()
            .any(|name| flag(name))
    {
        return Err("simulation options require --demo".into());
    }
    // Offline packaging asks the exact target binary for its file list.
    // No station volume or credentials are needed to produce it.
    if args.first().is_some_and(|arg| arg == "web-files") {
        for file in assets::web_files(demo) {
            println!("{file}");
        }
        return Ok(());
    }
    let home = PathBuf::from(val("--data").ok_or("provide --data DIR")?);
    match args.first().map(|v| v.as_str()) {
        Some("init") => {
            return storage::init(
                &home,
                val("--admin").ok_or("provide --admin NAME")?,
                demo,
                flag("--password-stdin"),
                val("--demo-utc"),
            );
        }
        Some("password") => {
            return storage::password(
                &home,
                val("--admin").ok_or("provide --admin NAME")?,
                demo,
                flag("--password-stdin"),
                flag("--demo-short-password"),
            );
        }
        Some("serve") => {}
        _ => return Err("expected init, password or serve".into()),
    }
    let addr: SocketAddr = val("--listen").unwrap_or("127.0.0.1:8170").parse()?;
    if !addr.ip().is_loopback() || addr.port() == 0 {
        return Err("loopback address with explicit port required".into());
    }
    let http = flag("--http-local");
    let origin = if http {
        format!("http://{addr}")
    } else {
        let u = val("--origin")
            .ok_or("provide --origin https://host or explicitly opt in to --http-local")?;
        if !u.starts_with("https://") || u[8..].contains(['/', '?', '#', '@']) || u.len() < 9 {
            return Err("invalid origin".into());
        }
        u.to_string()
    };
    if demo && !http {
        return Err("demo is for local loopback only".into());
    }
    let keys = storage::start(&home, demo)?;
    let cartridge = val("--cartridge").map(PathBuf::from);
    if cartridge.is_some() && !demo {
        return Err("cartridge requires --demo".into());
    }
    let web = PathBuf::from(val("--web").unwrap_or("../web"));
    let app = Arc::new(App {
        home,
        web,
        cartridge,
        assets: assets::Roots::new(val("--cesium"), val("--geography"), val("--brand"))?,
        demo,
        http,
        keys,
        origin: origin.clone(),
        dummy: auth::hash(&auth::random()).map_err(|_| "password hashing failed")?,
        gate: Arc::new(tokio::sync::Semaphore::new(24)),
    });
    let router = Router::new()
        .route("/api/v1/{*path}", any(dispatch))
        .fallback(asset)
        .layer(DefaultBodyLimit::max(blue_edge::MAX_ARTIFACT as usize))
        .layer(middleware::from_fn_with_state(app.clone(), guard))
        .with_state(app);
    let listener = tokio::net::TcpListener::bind(addr).await?;
    eprintln!(
        "Blue Dog {} station serving {origin}/ and {origin}/ops/",
        if demo { "isolated demo" } else { "private" }
    );
    axum::serve(listener, router)
        .with_graceful_shutdown(async {
            let _ = tokio::signal::ctrl_c().await;
        })
        .await?;
    Ok(())
}
