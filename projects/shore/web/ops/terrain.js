import { sha256 } from "../display.js";
async function assets() {
  window.CESIUM_BASE_URL = new URL("../cesium/", import.meta.url).href;
  if (!document.getElementById("cesium-style")) {
    const style = document.createElement("link");
    style.id = "cesium-style";
    style.rel = "stylesheet";
    style.href = window.CESIUM_BASE_URL + "Widgets/widgets.css";
    document.head.append(style);
  }
  const load = async (path) => {
    const response = await fetch(
      new URL("../geography/" + path, import.meta.url),
      {
        cache: "force-cache",
        credentials: "omit",
        mode: "same-origin",
      },
    );
    if (!response.ok) throw Error(path + " unavailable");
    return response;
  };
  const [C, region, relief, picture] = await Promise.all([
    import("../geography/engine.js"),
    load("region.json"),
    load("relief.bin"),
    load("imagery.jpg"),
  ]);
  const meta = await region.json(),
    buffer = await relief.arrayBuffer(),
    image = await picture.arrayBuffer();
  if (
    meta.width * meta.height * 4 !== buffer.byteLength ||
    (await sha256(buffer)) !== meta.sha256 ||
    (await sha256(image)) !== meta.photo
  )
    throw Error("Changed geographic source");
  return {
    C,
    meta,
    dem: new Float32Array(buffer),
    image: new URL("../geography/imagery.jpg", import.meta.url).href,
  };
}
let local;
function terrain({ C, dem, meta }) {
  const tilingScheme = new C.GeographicTilingScheme(),
    side = 65;
  const { west, north, width, height } = meta;
  return new C.CustomHeightmapTerrainProvider({
    tilingScheme,
    width: side,
    height: side,
    credit: "USGS 3DEP · The National Map",
    callback(x, y, level) {
      const rect = tilingScheme.tileXYToRectangle(x, y, level);
      const field = new Float32Array(side * side);
      const dx = (C.Math.toDegrees(rect.width) * 3600) / (side - 1),
        dy = (C.Math.toDegrees(rect.height) * 3600) / (side - 1);
      const x0 = (C.Math.toDegrees(rect.west) - west) * 3600,
        y0 = (north - C.Math.toDegrees(rect.north)) * 3600;
      for (let v = 0; v < side; v++) {
        const b = y0 + v * dy,
          j = Math.floor(b),
          g = b - j;
        if (j < 0 || j >= height - 1) continue;
        for (let u = 0; u < side; u++) {
          const a = x0 + u * dx,
            i = Math.floor(a),
            f = a - i;
          if (i < 0 || i >= width - 1) continue;
          const k = j * width + i;
          field[v * side + u] =
            (1 - g) * ((1 - f) * dem[k] + f * dem[k + 1]) +
            g * ((1 - f) * dem[k + width] + f * dem[k + width + 1]);
        }
      }
      return field;
    },
  });
}
function arrow(color) {
  return (
    "data:image/svg+xml," +
    encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 42" width="36" height="42"><path d="M18 3 33 38 18 32 3 38Z" fill="${color}" stroke="#08283e" stroke-width="3.5" stroke-linejoin="round"/></svg>`,
    )
  );
}

// A perspective layer driven by the same delivered fixes and cursor as the
// planar chart. It owns a camera and drawable objects, never a separate clock.
export async function mountTerrain(stage, { focusBoat, pan }) {
  let info;
  try {
    info = await (local ??= assets());
  } catch (e) {
    local = null;
    throw e;
  }
  const { C, meta } = info;
  let tilted = true,
    viewer,
    lastFix;
  const entities = new Map();
  stage.tabIndex = 0;
  function position(p) {
    return C.Cartesian3.fromDegrees(p.lon_deg, p.lat_deg, meta.water + 8);
  }
  function camera(center, range) {
    if (!viewer) return;
    viewer.camera.lookAt(
      center,
      new C.HeadingPitchRange(0, C.Math.toRadians(tilted ? -59 : -90), range),
    );
    viewer.camera.lookAtTransform(C.Matrix4.IDENTITY);
    viewer.scene.requestRender();
  }
  function home() {
    if (!viewer) return;
    const aspect = stage.clientWidth / stage.clientHeight;
    camera(
      C.Cartesian3.fromDegrees(-121.395, 45.704, meta.water),
      Math.max(15500, 14500 / Math.max(0.54, Math.min(1, aspect))),
    );
  }
  const clip = C.Rectangle.fromDegrees(...meta.bounds);
  const photo = await C.SingleTileImageryProvider.fromUrl(info.image, {
    rectangle: clip,
    credit: "USGS · USDA NAIP",
  });

  viewer = new C.CesiumWidget(stage, {
    baseLayer: false,
    skyBox: false,
    skyAtmosphere: false,
    terrainProvider: terrain(info),
    scene3DOnly: true,
    requestRenderMode: true,
    maximumRenderTimeChange: Infinity,
    contextOptions: { webgl: { preserveDrawingBuffer: true } },
  });
  const scene = viewer.scene;
  scene.globe.baseColor = C.Color.fromCssColorString("#1b4258");
  scene.globe.cartographicLimitRectangle = clip;
  scene.backgroundColor = scene.globe.baseColor;
  scene.globe.showGroundAtmosphere = false;
  scene.fog.enabled = false;
  scene.globe.maximumScreenSpaceError = 3;
  scene.screenSpaceCameraController.minimumZoomDistance = 60;
  scene.screenSpaceCameraController.maximumZoomDistance = 50000;
  viewer.imageryLayers.addImageryProvider(photo);
  for (const site of [meta.sites[0], meta.sites[3], meta.sites.at(-1)]) {
    viewer.entities.add({
      name: "landmark",
      position: C.Cartesian3.fromDegrees(
        site.longitude,
        site.latitude - 0.008,
        meta.water + 220,
      ),
      label: {
        text: site.name,
        show: stage.clientWidth > 550,
        font: "600 13px sans-serif",
        fillColor: C.Color.WHITE,
        outlineColor: C.Color.BLACK,
        outlineWidth: 4,
        style: C.LabelStyle.FILL_AND_OUTLINE,
        disableDepthTestDistance: Infinity,
        distanceDisplayCondition: new C.DistanceDisplayCondition(2000, 50000),
      },
    });
  }
  const dynamic = [];
  const symbol = (v, selected) => {
    const tint = v.stale ? "#ffbf67" : selected ? "#59f5eb" : "#b9d9ee";
    const color = C.Color.fromCssColorString(tint);
    const entity = viewer.entities.add({
      position: position(v.sample),
      ...(Number.isFinite(v.heading)
        ? {
            billboard: {
              image: arrow(tint),
              width: selected ? 29 : 21,
              height: selected ? 34 : 25,
              rotation: -C.Math.toRadians(v.heading),
              alignedAxis: C.Cartesian3.UNIT_Z,
              disableDepthTestDistance: Infinity,
            },
          }
        : {
            point: {
              pixelSize: 12,
              color,
              outlineColor: C.Color.BLACK,
              outlineWidth: 2,
              disableDepthTestDistance: Infinity,
            },
          }),
      label: {
        text: (selected ? "◆ " : "") + v.name + (v.stale ? " !" : ""),
        show: selected || stage.clientWidth > 580,
        font: "bold 13px sans-serif",
        fillColor: color,
        showBackground: true,
        backgroundColor: C.Color.fromCssColorString("#0d1b26").withAlpha(0.87),
        pixelOffset: new C.Cartesian2(0, -31),
        disableDepthTestDistance: Infinity,
      },
    });
    entities.set(v.id, entity);
    dynamic.push(entity);
    return color;
  };
  function sync(fleet, focus, { trail, follow, estimates }) {
    viewer.entities.suspendEvents();
    try {
      for (const o of dynamic) viewer.entities.remove(o);
      dynamic.length = 0;
      entities.clear();
      lastFix = focus?.sample;
      for (const v of fleet) {
        if (!v.sample) continue;
        const color = symbol(v, v === focus);
        if (!trail) continue;
        const cuts = [0, ...v.breaks, v.history.length];
        for (let i = 1; i < cuts.length; i++) {
          const strip = v.history.slice(cuts[i - 1], cuts[i]);
          if (strip.length < 2) continue;
          dynamic.push(
            viewer.entities.add({
              polyline: {
                positions: strip.map(position),
                arcType: C.ArcType.NONE,
                width: 4,
                material: new C.PolylineOutlineMaterialProperty({
                  color,
                  outlineColor: C.Color.fromCssColorString("#08283e"),
                  outlineWidth: 1,
                }),
              },
            }),
          );
        }
      }
      if (estimates)
        for (const e of focus?.science || []) {
          dynamic.push(
            viewer.entities.add({
              position: position(e.payload),
              point: {
                pixelSize: 6,
                color: C.Color.fromCssColorString("#ffe5ab"),
                outlineColor: C.Color.BLACK,
                outlineWidth: 1,
                disableDepthTestDistance: Infinity,
              },
            }),
          );
        }
    } finally {
      viewer.entities.resumeEvents();
    }
    if (follow && lastFix) locate(lastFix);
    scene.requestRender();
  }
  function locate(p) {
    if (p) camera(position(p), tilted ? 2850 : 2000);
  }
  function navigate(action) {
    if (action === "in" || action === "out") {
      const amount = Math.max(
        20,
        viewer.camera.positionCartographic.height * 0.32,
      );
      if (action === "in") viewer.camera.zoomIn(amount);
      else viewer.camera.zoomOut(amount);
      scene.requestRender();
    } else home();
  }
  viewer.screenSpaceEventHandler.setInputAction((event) => {
    const picked = scene.pick(event.position);
    for (const [id, obj] of entities)
      if (obj === picked?.id) {
        focusBoat(id);
        locate(lastFix);
        break;
      }
  }, C.ScreenSpaceEventType.LEFT_CLICK);
  const keys = (event) => {
    const direction = {
      ArrowUp: "moveUp",
      ArrowDown: "moveDown",
      ArrowRight: "moveRight",
      ArrowLeft: "moveLeft",
    }[event.key];
    if (direction) {
      event.preventDefault();
      pan();
      viewer.camera[direction](
        Math.max(10, viewer.camera.positionCartographic.height * 0.05),
      );
      scene.requestRender();
    } else if (["+", "=", "-"].includes(event.key)) {
      pan();
      navigate(event.key === "-" ? "out" : "in");
    }
  };
  stage.addEventListener("keydown", keys);
  stage.addEventListener("pointerdown", pan);
  stage.addEventListener("wheel", pan);
  const resize = new ResizeObserver(() => {
    if (stage.hidden) return;
    viewer.resize();
    for (const item of viewer.entities.values)
      if (item.name === "landmark") item.show = stage.clientWidth > 550;
    scene.requestRender();
  });
  resize.observe(stage);
  home();
  // The camera can finish setting up a frame before the relief or image
  // has decoded. Only report the layer ready once the globe has drawn.
  const ready = new Promise((resolve, reject) => {
    let frames = 0;
    const done = scene.postRender.addEventListener(() => {
      if (++frames > 2 && scene.globe.tilesLoaded) {
        done();
        clearTimeout(limit);
        resolve();
      } else scene.requestRender();
    });
    const limit = setTimeout(() => {
      done();
      reject(Error("Terrain tiles unavailable"));
    }, 20000);
  });
  stage.dataset.cesium = C.VERSION;
  return {
    sync,
    locate,
    navigate,
    ready,
    get tilted() {
      return tilted;
    },
    tilt() {
      tilted = !tilted;
      if (lastFix) locate(lastFix);
      else home();
    },
    destroy() {
      resize.disconnect();
      stage.removeEventListener("keydown", keys);
      stage.removeEventListener("pointerdown", pan);
      stage.removeEventListener("wheel", pan);
      viewer.destroy();
      stage.replaceChildren();
    },
  };
}
