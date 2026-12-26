//! Narrow static mounts. Never expose the station home, npm source tree or fixture exports.
use super::*;

// One inventory for live source mounts and the installed bundle. Public Watch,
// the sign-in screen and the authenticated GCS boot from the same document.
// The operator modules are client code. All data access stays behind the API.
const GCS: &[&str] = &[
    "base.css",
    "common.js",
    "display.js",
    "pose-geometry.js",
    "pose.js",
    "river.svg",
    "science.js",
    "station.js",
    "ops/index.html",
    "ops/entry.js",
    "ops/chart.js",
    "ops/deck.css",
    "ops/deck.js",
    "ops/fleet.js",
    "ops/ops.js",
    "ops/plotter.css",
    "ops/plotter.js",
    "ops/reach.js",
    "ops/sailing.js",
    "ops/service.js",
    "ops/tasks.js",
    "ops/telemetry-panel.css",
    "ops/telemetry-panel.js",
    "ops/terrain.js",
    "ops/watch.css",
    "ops/watch.js",
    "ops/weather-archive.js",
    "ops/weather.js",
    "ops/workspace.js",
];
const DEMO: &[&str] = &[
    "ops/simulator.js",
    "sim/index.html",
    "sim/clock.js",
    "sim/draft.js",
    "sim/host.js",
    "sim/link.js",
    "sim/solver.js",
    "sim/vessel.js",
];

/// Enumerate only the reviewed browser files, excluding the static sandbox
/// worker and its local station, journal, fixtures and research tools.
pub fn web_files(demo: bool) -> impl Iterator<Item = &'static str> {
    GCS.iter().chain(if demo { DEMO } else { &[] }).copied()
}

pub async fn web(app: &App, path: &str) -> Result<(&'static str, Vec<u8>)> {
    if !web_files(app.demo).any(|file| path == file) {
        return Err(missing());
    }
    let mime = match path.rsplit('.').next() {
        Some("html") => "text/html; charset=utf-8",
        Some("js") => "application/javascript",
        Some("css") => "text/css",
        Some("svg") => "image/svg+xml",
        _ => return Err(missing()),
    };
    let root = tokio::fs::canonicalize(&app.web)
        .await
        .map_err(|_| missing())?;
    let file = root.join(path);
    if tokio::fs::canonicalize(&file)
        .await
        .map_err(|_| missing())?
        != file
    {
        return Err(missing());
    }
    Ok((mime, tokio::fs::read(file).await.map_err(|_| missing())?))
}

pub struct Roots {
    pub cesium: Option<PathBuf>,
    geography: Option<PathBuf>,
    brand: Option<PathBuf>,
}
impl Roots {
    pub fn terrain(&self) -> bool {
        self.cesium.is_some() && self.geography.is_some()
    }

    pub fn new(
        cesium: Option<&str>,
        geography: Option<&str>,
        brand: Option<&str>,
    ) -> std::io::Result<Self> {
        let directory = |p: Option<&str>| p.map(std::fs::canonicalize).transpose();
        Ok(Self {
            cesium: directory(cesium)?,
            geography: directory(geography)?,
            brand: directory(brand)?,
        })
    }
}
pub async fn serve(roots: &Roots, path: &str) -> Result<Response> {
    let (mount, name) = path.split_once('/').ok_or_else(missing)?;
    if name.split('/').any(|s| {
        s.is_empty()
            || s.starts_with('.')
            || !s
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"-._".contains(&b))
    }) {
        return Err(missing());
    }
    let root = match mount {
        "cesium"
            if matches!(name, "Cesium.js" | "index.js")
                || ["Widgets/", "Workers/", "Assets/", "ThirdParty/"]
                    .iter()
                    .any(|p| name.starts_with(p)) =>
        {
            &roots.cesium
        }
        "geography"
            if matches!(
                name,
                "region.json" | "relief.bin" | "imagery.jpg" | "engine.js"
            ) =>
        {
            &roots.geography
        }
        "brand"
            if matches!(
                name,
                "blue-dog.svg"
                    | "blue-dog-small-on-blue.svg"
                    | "ink/blue-dog-small-white.svg"
                    | "ink/blue-dog-wide-white.svg"
            ) =>
        {
            &roots.brand
        }
        _ => return Err(missing()),
    }
    .as_ref()
    .ok_or_else(missing)?;
    let mime = match name.rsplit_once('.').map(|(_, s)| s) {
        Some("js" | "mjs") => "application/javascript",
        Some("css") => "text/css",
        Some("json") => "application/json",
        Some("svg") => "image/svg+xml",
        Some("png") => "image/png",
        Some("jpg" | "jpeg") => "image/jpeg",
        Some("gif") => "image/gif",
        Some("webp") => "image/webp",
        Some("bin" | "ktx2" | "glb" | "basis" | "xml") => "application/octet-stream",
        Some("wasm") => "application/wasm",
        Some("woff2") => "font/woff2",
        _ => return Err(missing()),
    };
    let file = tokio::fs::canonicalize(root.join(name))
        .await
        .map_err(|_| missing())?;
    if !file.starts_with(root) {
        return Err(missing());
    }
    let bytes = tokio::fs::read(file).await.map_err(|_| missing())?;
    Ok(([(header::CONTENT_TYPE, mime)], bytes).into_response())
}
