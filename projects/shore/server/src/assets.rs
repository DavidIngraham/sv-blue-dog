//! Narrow static mounts. Never expose the station home, npm source tree or fixture exports.
use super::*;

pub struct Roots {
    pub cesium: Option<PathBuf>,
    geography: Option<PathBuf>,
    brand: Option<PathBuf>,
}
impl Roots {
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
