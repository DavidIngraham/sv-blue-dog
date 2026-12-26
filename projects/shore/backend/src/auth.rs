//! Separate session and device identities. A human mutation also needs a session CSRF token.
use super::*;
use argon2::{Argon2, PasswordHash, PasswordHasher, PasswordVerifier, password_hash::SaltString};
use rand_core::{OsRng, RngCore};
use subtle::ConstantTimeEq;

pub fn random() -> String {
    let mut bytes = [0u8; 32];
    OsRng.fill_bytes(&mut bytes);
    hex::encode(bytes)
}
pub fn hash(password: &str) -> Result<String> {
    if !(15..=256).contains(&password.chars().count()) || password.trim().is_empty() {
        return Err(bad("choose 15-256 characters"));
    }
    encode(password)
}
pub fn encode(password: &str) -> Result<String> {
    Argon2::default()
        .hash_password(password.as_bytes(), &SaltString::generate(&mut OsRng))
        .map(|x| x.to_string())
        .map_err(|_| internal())
}
pub fn username(s: &str) -> Result<()> {
    if s.len() > 64 || s.contains(['/', ':']) {
        return Err(bad("invalid username"));
    }
    id(s)
}
pub struct Human {
    pub name: String,
    admin: bool,
    vessels: Vec<String>,
    csrf: String,
    expires: i64,
    session: String,
}
impl Human {
    pub fn session_id(&self) -> &str {
        &self.session
    }
    pub fn require_admin(&self) -> Result<()> {
        if self.admin { Ok(()) } else { Err(denied()) }
    }
    pub fn vessel(&self, r: &Request, vessel: &str) -> Result<()> {
        id(vessel)?;
        if !self.admin && !self.vessels.iter().any(|item| item == vessel) {
            return Err(denied());
        }
        if !r
            .db
            .prepare("SELECT 1 FROM vessels WHERE id=?")?
            .exists([vessel])?
        {
            return Err(missing());
        }
        Ok(())
    }
    pub fn access(&self) -> Option<&str> {
        (!self.admin).then_some(&self.name)
    }
    fn dto(&self, r: &Request) -> Value {
        json!({"username":self.name,"role":if self.admin{"admin"}else{"operator"},"vessels":self.vessels,"csrf":self.csrf,"expires_utc":self.expires,"demo":r.app.demo,"station_utc":r.now})
    }
}
fn assignments(db: &Connection, who: &str) -> Result<Vec<String>> {
    Ok(db
        .prepare("SELECT vessel FROM access WHERE username=? ORDER BY vessel")?
        .query_map([who], |r| r.get(0))?
        .collect::<rusqlite::Result<Vec<_>>>()?)
}
fn cookie_name(r: &Request) -> &'static str {
    if r.app.http {
        "blue_local"
    } else {
        "__Host-blue"
    }
}
fn issue(r: &Request, body: Value, token: &str, age: i64) -> Result<Response> {
    let secure = if r.app.http { "" } else { "; Secure" };
    let cookie = format!(
        "{}={}; Path=/; HttpOnly; SameSite=Strict; Max-Age={}{}",
        cookie_name(r),
        token,
        age,
        secure
    );
    Ok(([(header::SET_COOKIE, cookie)], Json(body)).into_response())
}
fn session(r: &Request, key: &str) -> Result<Human> {
    let mut human=r.db.query_row("SELECT s.username,u.role,s.csrf,s.expires FROM sessions s JOIN users u ON u.username=s.username WHERE s.hash=? AND s.expires>? AND u.enabled=1",params![key,r.now],|row|Ok(Human{name:row.get(0)?,admin:row.get::<_,String>(1)?=="admin",vessels:vec![],csrf:row.get(2)?,expires:row.get(3)?,session:key.into()})).optional()?.ok_or_else(unauth)?;
    human.vessels = assignments(r.db, &human.name)?;
    Ok(human)
}
pub fn user(r: &Request) -> Result<Human> {
    if r.headers.contains_key(header::AUTHORIZATION) {
        return Err(unauth());
    }
    let prefix = format!("{}=", cookie_name(r));
    let token = header_text(r.headers, "cookie")
        .split(';')
        .find_map(|v| v.trim().strip_prefix(&prefix))
        .ok_or_else(unauth)?;
    let human = session(r, &sha256(token.as_bytes()))?;
    if r.method != "GET"
        && !bool::from(
            human
                .csrf
                .as_bytes()
                .ct_eq(header_text(r.headers, "x-csrf-token").as_bytes()),
        )
    {
        return Err(denied());
    }
    Ok(human)
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Credentials {
    username: String,
    password: String,
}

pub fn login(r: &Request) -> Result<Response> {
    let q: Credentials = parse(r.body)?;
    username(&q.username)?;
    if q.password.len() > 1024 {
        return Err(unauth());
    }
    r.db.execute("DELETE FROM attempts WHERE start<=?", [r.now - 60])?;
    let failed=r.db.query_row("SELECT coalesce(sum(failures),0),coalesce(max(CASE WHEN name=? THEN failures ELSE 0 END),0) FROM attempts",[&q.username],|row|Ok((row.get::<_,i64>(0)?,row.get::<_,i64>(1)?)))?;
    if failed.0 >= 40 || failed.1 >= 6 {
        return Err(Failure(StatusCode::TOO_MANY_REQUESTS, "retry later".into()));
    }
    let stored =
        r.db.query_row(
            "SELECT credential FROM users WHERE username=? AND enabled=1",
            [&q.username],
            |row| row.get::<_, String>(0),
        )
        .optional()?;
    let phc =
        PasswordHash::new(stored.as_deref().unwrap_or(&r.app.dummy)).map_err(|_| internal())?;
    if Argon2::default()
        .verify_password(q.password.as_bytes(), &phc)
        .is_err()
        || stored.is_none()
    {
        r.db.execute("INSERT INTO attempts VALUES(?,1,?) ON CONFLICT(name) DO UPDATE SET failures=failures+1",params![q.username,r.now])?;
        r.audit("anonymous", "login_denied", "session")?;
        // Commit the failed-attempt counter even though authentication failed.
        return Ok(unauth().into_response());
    }
    r.db.execute("DELETE FROM attempts WHERE name=?", [&q.username])?;
    r.db.execute("DELETE FROM sessions WHERE expires<=?", [r.now])?;
    let token = random();
    let digest = sha256(token.as_bytes());
    let lifetime = 8 * 3600;
    r.db.execute(
        "INSERT INTO sessions VALUES(?,?,?,?)",
        params![digest, q.username, random(), r.now + lifetime],
    )?;
    r.audit(&q.username, "login", "session")?;
    issue(r, session(r, &digest)?.dto(r), &token, lifetime)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Assignment {
    username: Option<String>,
    password: Option<String>,
    role: String,
    vessels: Vec<String>,
    enabled: Option<bool>,
}
fn assign(r: &Request, h: &Human, edit: Option<&str>) -> Result<Response> {
    let q: Assignment = parse(r.body)?;
    if !matches!(q.role.as_str(), "operator" | "admin") {
        return Err(bad("unknown role"));
    }
    let name = match edit {
        Some(name) => {
            if q.username.is_some() || q.password.is_some() {
                return Err(bad("role changes must not include credentials"));
            }
            let enabled = q.enabled.ok_or_else(|| bad("enabled required"))?;
            if r.db.execute(
                "UPDATE users SET role=?,enabled=? WHERE username=?",
                params![q.role, enabled, name],
            )? == 0
            {
                return Err(missing());
            }
            if !r
                .db
                .prepare("SELECT 1 FROM users WHERE role='admin' AND enabled=1")?
                .exists([])?
            {
                return Err(conflict("cannot disable final administrator"));
            }
            r.db.execute("DELETE FROM sessions WHERE username=?", [name])?;
            r.db.execute("DELETE FROM access WHERE username=?", [name])?;
            name
        }
        None => {
            let name = q
                .username
                .as_deref()
                .ok_or_else(|| bad("username required"))?;
            username(name)?;
            let pass = hash(q.password.as_deref().unwrap_or(""))?;
            r.db.execute(
                "INSERT INTO users VALUES(?,?,?,?)",
                params![name, pass, q.role, q.enabled.unwrap_or(true)],
            )?;
            name
        }
    };
    for vessel in &q.vessels {
        h.vessel(r, vessel)?;
        r.db.execute("INSERT INTO access VALUES(?,?)", params![name, vessel])?;
    }
    r.audit(
        &h.name,
        if edit.is_some() {
            "access_updated"
        } else {
            "user_created"
        },
        name,
    )?;
    ok(
        json!({"username":name,"role":q.role,"enabled":q.enabled.unwrap_or(true),"vessels":q.vessels}),
    )
}

pub fn manage(r: &Request, h: &Human, path: &[&str]) -> Result<Response> {
    match (r.method, path) {
        ("GET", ["session"]) => return ok(h.dto(r)),
        ("DELETE", ["session"]) => {
            r.db.execute("DELETE FROM sessions WHERE hash=?", [&h.session])?;
            r.audit(&h.name, "logout", "session")?;
            return issue(r, json!({"ok":true}), "", 0);
        }
        ("GET", ["vessels"]) => {
            let rows=r.db.prepare("SELECT id,label FROM vessels WHERE ?1 IS NULL OR id IN (SELECT vessel FROM access WHERE username=?1) ORDER BY id")?.query_map([h.access()],|row|Ok(json!({"vessel_id":row.get::<_,String>(0)?,"label":row.get::<_,String>(1)?})))?.collect::<rusqlite::Result<Vec<_>>>()?;
            return ok(json!({"vessels":rows}));
        }
        _ => h.require_admin()?,
    }
    match (r.method, path) {
        ("POST", ["vessels"]) => {
            #[derive(Deserialize)]
            #[serde(deny_unknown_fields)]
            struct Vessel {
                vessel_id: String,
                label: String,
            }
            let q: Vessel = parse(r.body)?;
            id(&q.vessel_id)?;
            if q.label.is_empty() || q.label.len() > 128 || q.label.chars().any(char::is_control) {
                return Err(bad("invalid label"));
            }
            r.db.execute(
                "INSERT INTO vessels VALUES(?,?)",
                params![q.vessel_id, q.label],
            )?;
            r.audit(&h.name, "vessel_created", &q.vessel_id)?;
            ok(json!({"vessel_id":q.vessel_id,"label":q.label}))
        }
        ("GET", ["users"]) => {
            let mut rows = vec![];
            let mut stmt =
                r.db.prepare("SELECT username,role,enabled FROM users ORDER BY username")?;
            let mut result = stmt.query([])?;
            while let Some(row) = result.next()? {
                let name: String = row.get(0)?;
                rows.push(json!({"username":name,"role":row.get::<_,String>(1)?,"enabled":row.get::<_,bool>(2)?,"vessels":assignments(r.db,&name)?}))
            }
            ok(json!({"users":rows}))
        }
        ("POST", ["users"]) => assign(r, h, None),
        ("PUT", ["users", name]) => assign(r, h, Some(name)),
        ("POST", ["devices"]) => {
            #[derive(Deserialize)]
            #[serde(deny_unknown_fields)]
            struct Device {
                vessel_id: String,
                source_id: String,
                scope: String,
            }
            let q: Device = parse(r.body)?;
            h.vessel(r, &q.vessel_id)?;
            id(&q.source_id)?;
            if !matches!(q.scope.as_str(), "telemetry" | "control") {
                return Err(bad("invalid device scope"));
            }
            let token = random();
            r.db.execute(
                "INSERT INTO devices(hash,vessel,source,scope) VALUES(?,?,?,?)",
                params![sha256(token.as_bytes()), q.vessel_id, q.source_id, q.scope],
            )?;
            let n = r.db.last_insert_rowid();
            r.audit(&h.name, "device_created", &n.to_string())?;
            ok(json!({"id":n,"token":token}))
        }
        ("GET", ["devices"]) => {
            let rows=r.db.prepare("SELECT id,vessel,source,scope,enabled FROM devices ORDER BY id")?.query_map([],|row|Ok(json!({"id":row.get::<_,i64>(0)?,"vessel_id":row.get::<_,String>(1)?,"source_id":row.get::<_,String>(2)?,"scope":row.get::<_,String>(3)?,"enabled":row.get::<_,bool>(4)?})))?.collect::<rusqlite::Result<Vec<_>>>()?;
            ok(json!({"devices":rows}))
        }
        ("DELETE", ["devices", n]) => {
            if r.db
                .execute("UPDATE devices SET enabled=0 WHERE id=?", [number(n)?])?
                == 0
            {
                return Err(missing());
            }
            r.audit(&h.name, "device_revoked", n)?;
            ok(json!({"ok":true}))
        }
        ("GET", ["audit"]) => {
            let (after, limit) = r.page()?;
            let entries=r.db.prepare("SELECT id,utc,actor,action,target FROM audit WHERE id>? ORDER BY id LIMIT ?")?.query_map([after,limit],|row|Ok(json!({"id":row.get::<_,i64>(0)?,"utc_s":row.get::<_,i64>(1)?,"actor":row.get::<_,String>(2)?,"action":row.get::<_,String>(3)?,"target":row.get::<_,String>(4)?})))?.collect::<rusqlite::Result<Vec<_>>>()?;
            ok(
                json!({"next":entries.last().map(|v|v["id"].as_i64().unwrap()).unwrap_or(after),"entries":entries}),
            )
        }
        _ => Err(missing()),
    }
}
