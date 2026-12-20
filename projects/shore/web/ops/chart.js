// All chart and object coordinates are local east / north metres.
export function mountChart({
  fleet,
  state,
  plotter,
  current,
  reported,
  historyOf,
  blocked,
  render,
  draft,
  putPoint,
  placeMark,
  focusBoat,
  openObject,
  pan,
}) {
  const map = document.querySelector("#map"),
    c = map.getContext("2d");
  const pad = (n) => String(n).padStart(2, "0"),
    rad = Math.PI / 180,
    ink = "#091826";
  const terrain = document.createElement("canvas");
  let A,
    w,
    h,
    mp,
    paths = {},
    pose = [1600, -780, 7920],
    fitted = false,
    occupied = [],
    panning = null,
    hover = null;
  function dem(d) {
    const z = new Uint16Array(
      Uint8Array.from(atob(d.elev), (q) => q.charCodeAt(0)).buffer,
    );
    const k = 4,
      n = (terrain.width = (d.n - 1) * k),
      m = (terrain.height = (d.m - 1) * k),
      ctx = terrain.getContext("2d");
    const bg = ctx.createImageData(n, m),
      out = bg.data;
    for (let y = 0, idx = 0; y < m; y++)
      for (let x = 0; x < n; x++) {
        const i = Math.floor(y / k) * d.n + Math.floor(x / k),
          u = (x % k) / k,
          v = (y % k) / k,
          a = z[i],
          b = z[i + 1],
          e = z[i + d.n],
          f = z[i + d.n + 1],
          elev = ((1 - u) * a + u * b) * (1 - v) + ((1 - u) * e + u * f) * v,
          dx = (b - a) * (1 - v) + (f - e) * v,
          dy = (e - a) * (1 - u) + (f - b) * u,
          shade = (dx * 0.9 + dy * 0.7) / Math.sqrt(130 + dx * dx + dy * dy),
          contour =
            elev > 35
              ? Math.max(
                  0,
                  1 -
                    Math.abs(elev - Math.round(elev / 42) * 42) /
                      Math.max(1.5, Math.hypot(dx, dy) * 0.22),
                )
              : 0,
          lum =
            shade * 14 +
            Math.sqrt(Math.max(0, elev - 22)) * 0.46 +
            contour * 9 +
            (Math.random() - 0.5) * 2;
        out[idx++] = 28 + lum;
        out[idx++] = 48 + lum;
        out[idx++] = 54 + lum;
        out[idx++] = 255;
      }
    ctx.putImageData(bg, 0, 0);
    // Soften only the visual DEM at its own coverage edge. Water, depth
    // classes and boundaries are drawn separately at their original locations.
    ctx.globalCompositeOperation = "destination-in";
    for (const v of [
      [0, 0, n, 0],
      [0, 0, 0, m],
    ]) {
      const shade = ctx.createLinearGradient(...v);
      const distance = v[2] ? 0.04 : 0.12;
      shade.addColorStop(0, "transparent");
      shade.addColorStop(distance, "black");
      shade.addColorStop(1 - distance, "black");
      shade.addColorStop(1, "transparent");
      ctx.fillStyle = shade;
      ctx.fillRect(0, 0, n, m);
    }
    ctx.globalCompositeOperation = "source-over";
  }
  function init(a) {
    A = a;
    dem(a.terrain);
    for (const [name, rings] of Object.entries(a.chart)) {
      const p = new Path2D();
      for (const ring of rings) {
        ring.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y)));
        p.closePath();
      }
      paths[name] = p;
    }
    new ResizeObserver(resize).observe(map);
    resize();
  }
  function resize() {
    const dpr = Math.min(devicePixelRatio, 2);
    w = map.clientWidth;
    h = map.clientHeight;
    if (!w || !h) return;
    map.width = w * dpr;
    map.height = h * dpr;
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (fitted) navigate("reset");
    else paint();
  }
  function xy([x, y]) {
    return [w / 2 + (x - pose[0]) / mp, h / 2 - (y - pose[1]) / mp];
  }
  function en([x, y]) {
    return [
      Math.round(pose[0] + (x - w / 2) * mp),
      Math.round(pose[1] - (y - h / 2) * mp),
    ];
  }
  function geo([x, y]) {
    return (
      (A.oy + y / A.sy).toFixed(5) +
      "° N  " +
      Math.abs(A.ox + x / A.sx).toFixed(5) +
      "° W"
    );
  }
  function line(
    points,
    color,
    width = 1,
    dash = [],
    fill = null,
    closed = false,
  ) {
    if (!points.length) return;
    c.beginPath();
    c.moveTo(...points[0]);
    for (const p of points.slice(1)) c.lineTo(...p);
    if (closed) c.closePath();
    if (fill) {
      c.fillStyle = fill;
      c.fill();
    }
    c.setLineDash(dash);
    c.strokeStyle = color;
    c.lineWidth = width;
    c.stroke();
    c.setLineDash([]);
  }
  function circle(p, r, color, width = 1, fill, dash = []) {
    c.beginPath();
    c.arc(...p, r, 0, Math.PI * 2);
    c.strokeStyle = color;
    c.lineWidth = width;
    if (fill) {
      c.fillStyle = fill;
      c.fill();
    }
    c.setLineDash(dash);
    c.stroke();
    c.setLineDash([]);
  }
  function label(
    text,
    x,
    y,
    color = "#acc2c9",
    font = '500 11px "Segoe UI"',
    align = "center",
  ) {
    c.font = font;
    c.textAlign = align;
    c.lineJoin = "round";
    c.lineWidth = 3.5;
    c.strokeStyle = "#0a1725ba";
    c.strokeText(text, x, y);
    c.fillStyle = color;
    c.fillText(text, x, y);
  }
  function tag(text, x, y, color, active) {
    c.font = '600 12px "Segoe UI"';
    c.textAlign = "left";
    const length = c.measureText(text).width;
    x = Math.max(1, Math.min(w - length - 16, x));
    y = Math.max(30, Math.min(h - 43, y));
    c.beginPath();
    c.roundRect(x, y - 12, length + 14, 21, 3);
    c.fillStyle = active ? color : "#091928ee";
    c.fill();
    c.strokeStyle = active ? "#a3ffff" : color + "66";
    c.lineWidth = 0.9;
    c.stroke();
    c.fillStyle = active ? ink : color;
    c.fillText(text, x + 7, y + 2);
  }
  function background() {
    c.fillStyle = "#152730";
    c.fillRect(0, 0, w, h);
    const d = A.terrain,
      corner = xy([d.left, d.top]);
    c.drawImage(
      terrain,
      ...corner,
      (d.right - d.left) / mp,
      (d.top - d.bottom) / mp,
    );
    c.save();
    c.translate(...xy([0, 0]));
    c.scale(1 / mp, -1 / mp);
    const colors = {
      unknown: "#234453",
      shoal: "#17516a",
      deep: "#103b58",
      channel: "#0d324d",
      dry: "#525549",
      bridge: "#67818e",
    };
    for (const [key, color] of Object.entries(colors)) {
      c.fillStyle = color;
      c.fill(paths[key], "evenodd");
      c.strokeStyle = "#41849b77";
      c.lineWidth = mp * 0.7;
      c.stroke(paths[key]);
    }
    c.strokeStyle = "#76b8c8ae";
    c.lineWidth = mp * 1.15;
    c.stroke(paths.shore);
    c.setLineDash([4 * mp, 6 * mp]);
    c.strokeStyle = "#6aa2be65";
    c.lineWidth = mp;
    c.stroke(paths.fairway);
    c.setLineDash([]);
    c.restore();
    const [west, north] = en([0, 0]),
      [east, south] = en([w, h]);
    const step = mp < 3 ? 250 : mp < 12 ? 1000 : 2000;
    for (let i = Math.ceil(west / step); i * step < east; i++) {
      const x = xy([i * step, 0])[0];
      line(
        [
          [x, 0],
          [x, h],
        ],
        "#9ec4cd13",
      );
      line(
        [
          [x, 0],
          [x, 6],
        ],
        "#b9dfdf88",
      );
    }
    for (let i = Math.ceil(south / step); i * step < north; i++) {
      const y = xy([0, i * step])[1];
      line(
        [
          [0, y],
          [w, y],
        ],
        "#9ec4cd13",
      );
      line(
        [
          [w - 6, y],
          [w, y],
        ],
        "#b9dfdf88",
      );
    }
    if (mp < 17)
      for (const [u, v, type] of A.marks) {
        const [x, y] = xy([u, v]);
        if (type === "OBSTRN") {
          line(
            [
              [x - 2, y - 2],
              [x + 2, y + 2],
            ],
            "#e99776",
          );
          line(
            [
              [x - 2, y + 2],
              [x + 2, y - 2],
            ],
            "#e99776",
          );
        } else {
          line(
            [
              [x, y - 3],
              [x - 3, y + 3],
              [x + 3, y + 3],
            ],
            "#95b7b4",
            0.9,
            [],
            "#102836",
            true,
          );
        }
      }
    for (const [u, v, name, style] of [
      [mp > 16 ? -6080 : -7850, 1890, "Hood River Bridge"],
      [-7580, -1820, "HOOD RIVER", 1],
      [-5100, 2200, "BINGEN", 1],
      [-1610, -2580, "Eighteenmile Island"],
      [230, -2390, "MOSIER", 1],
      [4330, -1830, "Memaloose Island"],
      [8910, -1040, "LYLE", 1],
      [mp > 16 ? 6800 : 8240, mp > 16 ? -2940 : -2550, "Lyle Sandbar"],
      [2050, 1410, "W A S H I N G T O N", 2],
      [2770, -2610, "O R E G O N", 2],
    ]) {
      if (
        (mp > 12 && style !== 1 && u !== -7850 && u !== 8240) ||
        (style === 2 && mp > 15) ||
        (mp > 21 && style !== 1 && u !== -7850 && u !== 8240)
      )
        continue;
      const [x, y] = xy([u, v]);
      // Leave the top strip clear for heading, bearing and chart tools.
      const extent = name.length * 5 + 8;
      if (y < 81 || y > h - 44 || x < extent || x > w - extent) continue;
      label(
        name,
        x,
        y + (name === "MOSIER" && mp > 16 ? 28 : 0),
        style === 2 ? "#91a3a4" : "#b9c8ca",
        style === 2
          ? "600 11px Segoe UI"
          : style
            ? "650 13px Segoe UI"
            : "italic 13px Georgia",
      );
    }
    if (mp < 8.5 && !state.draft && !plotter.report(current()).goal) {
      const p = xy([-90, -1350]);
      c.save();
      c.translate(...p);
      c.rotate(-0.16);
      label(
        "C o l u m b i a   R i v e r",
        0,
        0,
        "#7298af",
        "italic 13px Georgia",
      );
      c.restore();
    }
  }
  function objectShape(obj, editing, chosen) {
    const coords = obj.points.map(xy);
    if (!coords.length) return;
    const kind = obj.kind,
      zone = kind === "Zone",
      haz = kind === "Hazard",
      point = kind === "Site" || kind === "Loiter" || kind === "Objective";
    const color = haz
      ? "#ff9872"
      : point
        ? "#e2ebff"
        : zone
          ? "#62e2cd"
          : "#92d4ff";
    let [x, y] = coords[0];
    if (!point) {
      if ((zone || haz) && coords.length >= 3) {
        line(
          coords,
          color,
          chosen ? 2.2 : 1.3,
          haz ? [] : [6, 4],
          color + "1f",
          true,
        );
        if (haz) {
          c.save();
          c.clip();
          for (let u = -h; u < w; u += 7)
            line(
              [
                [u, h],
                [u + h, 0],
              ],
              "#ff966477",
              1.4,
            );
          c.restore();
        }
      } else line(coords, color, 2, [6, 5]);
      for (const [u, v] of coords)
        circle([u, v], editing ? 5 : chosen ? 4 : 2, color, 1.5, ink);
      const b = coords.slice().sort((a, b) => a[1] - b[1])[0];
      x = b[0];
      y = b[1];
    } else {
      if (kind === "Loiter")
        circle([x, y], obj.radius / mp, color, 1.4, color + "1e", [5, 4]);
      c.save();
      c.translate(x, y);
      c.rotate(Math.PI / 4);
      c.fillStyle = ink;
      c.fillRect(-6, -6, 12, 12);
      c.strokeStyle = color;
      c.lineWidth = 1.5;
      c.strokeRect(-5, -5, 10, 10);
      c.restore();
      circle([x, y], 2, color, 1, color);
    }
    if (
      (chosen || (mp < 12 && (!plotter.on("forecast") || mp < 6))) &&
      obj.name &&
      x > 0 &&
      x < w &&
      y > 34 &&
      y < h - 30
    ) {
      const sign = obj.side || -1,
        d = sign * (obj.offset || 36) * (mp < 12 ? 1 : 0.75);
      line(
        [
          [x, y + sign * 7],
          [x + 12, y + d],
          [x + 28, y + d],
        ],
        color + "ad",
        1,
      );
      label(obj.name, x + 31, y + d + 4, color, "600 11px Segoe UI", "left");
    }
  }
  function boat(source) {
    if (!source || !reported(source)) return;
    const v = plotter.report(source),
      p = reported(source),
      pos = xy(p),
      [x, y] = pos;
    const selected = state.focus === v.id;
    const color = v.stale ? "#ffbf67" : selected ? "#59f5eb" : "#b9d9ee";
    const log = plotter.on("tracks") ? historyOf(source).map(xy) : [];
    for (let i = 1; i < log.length; i++) {
      if (v.breaks.has(i)) continue;
      c.globalAlpha = 0.27 + (0.68 * i) / log.length;
      line(
        log.slice(i - 1, i + 1),
        color,
        selected ? 2.1 : 1.25,
        v.stale ? [3, 4] : [],
      );
      if (
        i < log.length - 1 &&
        i % Math.max(1, Math.floor(log.length / 15)) === 0
      )
        circle(log[i], selected ? 2 : 1.4, color, 0.8, ink);
    }
    c.globalAlpha = 1;
    if (selected) {
      circle(pos, 22, color, 0.8, color + "14", [3, 3]);
      circle(pos, 16, color, 1.2);
    }
    c.save();
    c.translate(x, y);
    if (Number.isFinite(v.heading ?? v.course)) {
      c.rotate((v.heading ?? v.course) * rad);
      c.lineJoin = "round";
      line(
        [
          [0, -12],
          [8, 8],
          [0, 5],
          [-8, 8],
        ],
        ink,
        2.3,
        [],
        color,
        true,
      );
    } else circle([0, 0], 6, color, 1.6, ink);
    c.restore();
    if (v.faults.length) {
      const px = x + 13,
        py = y - 13;
      circle([px, py], 6.5, ink, 1.4, "#ffbf67");
      c.save();
      c.fillStyle = ink;
      c.font = "bold 11px Segoe UI";
      c.textAlign = "center";
      c.fillText("!", px, py + 4);
      c.restore();
    }
    if (
      x >= -12 &&
      x < w + 12 &&
      y > -10 &&
      y < h + 10 &&
      (mp < 16 || selected || fleet.length <= 6)
    ) {
      // Keep identifiers outside both rails, offset duplicate-site tracks
      // vertically and reserve a clear neighborhood for the focused boat.
      const side = x < 144 ? 1 : x > w - 142 ? -1 : Math.sign(v.label[0]);
      const vertical = y < 125 ? 1 : y > h - 110 ? -1 : Math.sign(v.label[1]);
      let best,
        score = Infinity;
      for (const dist of [35, 57, 80])
        for (const sign of [vertical, -vertical])
          for (const d of [side, -side]) {
            const vx = 24 * d,
              vy = dist * sign,
              L = x + vx - (vx < 0 ? 50 : 0),
              Y = y + vy;
            const collision = occupied.some(
              ([a, b]) => Math.abs(L - a) < 60 && Math.abs(Y - b) < 24,
            );
            const overlap = fleet.some((t) => {
              if (!reported(t)) return false;
              const [u, v] = xy(reported(t));
              return Math.abs(u - L - 25) < 45 && Math.abs(v - Y) < 24;
            });
            const cost =
              dist +
              (sign !== vertical ? 8 : 0) +
              (d !== side ? 13 : 0) +
              (collision ? 150 : 0) +
              (overlap ? 120 : 0) +
              (L < 65 || L + 52 > w - 55 ? 300 : 0) +
              (Y < 88 || Y > h - 52 ? 300 : 0);
            if (cost < score) {
              score = cost;
              best = [vx, vy, L, Y];
            }
          }
      const [vx, vy, L, Y] = best;
      occupied.push([L, Y]);
      line(
        [
          [x + Math.sign(vx) * 9, y + Math.sign(vy) * 12],
          [x + vx, y + vy],
        ],
        color + "ab",
        1,
      );
      tag(
        v.name + (v.stale ? "  !" : ""),
        x + vx - (vx < 0 ? 50 : 0),
        y + vy,
        color,
        selected,
      );
    }
  }
  // Visual bound only: clip illustrative tack cues at the first apparent
  // non-water cell or chart exclusion. This is neither a route nor a depth test.
  function tackLimit([from, to]) {
    const distance = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const cap = Math.min(1, (85 * mp) / distance);
    const hazards = state.objects
      .filter((o) => o.kind === "Hazard")
      .map((o) => {
        const path = new Path2D();
        o.points.forEach(([x, y], i) =>
          i ? path.lineTo(x, y) : path.moveTo(x, y),
        );
        path.closePath();
        return path;
      });
    c.save();
    c.resetTransform();
    let end = from;
    for (let u = 0; u <= cap; u += Math.min(0.1, 3 / distance)) {
      const [x, y] = from.map((x, i) => x + u * (to[i] - x));
      const hit = (p) => c.isPointInPath(p, x, y, "evenodd");
      if (
        ![paths.deep, paths.shoal, paths.channel].some(hit) ||
        hit(paths.dry) ||
        hazards.some(hit)
      )
        break;
      end = [x, y];
    }
    c.restore();
    return [xy(from), xy(end)];
  }
  // A group glyph replaces individually overlapping bow shapes at reach
  // scale. The representative stays at its own reported fix. Clicking zooms
  // and opens the exact roster even if the reports are coincident.
  const clusters = document.querySelector("#clusters"),
    picker = document.querySelector("#pick-boat");
  function selectGroup(group) {
    picker.replaceChildren();
    for (const id of group) {
      const v = fleet.find((q) => q.id === id);
      if (!v) continue;
      const b = document.createElement("button");
      b.dataset.vessel = id;
      b.textContent = v.name;
      picker.append(b);
    }
    const close = document.createElement("button");
    close.ariaLabel = "Close grouped fixes";
    close.textContent = "×";
    close.onclick = () => (picker.hidden = true);
    picker.append(close);
    picker.hidden = false;
    const p = reported(fleet.find((q) => q.id === group[0]));
    if (p) {
      fitted = false;
      pose = [...p, Math.min(460, pose[2])];
    }
    paint();
  }
  function vessels(focused) {
    const groups = [];
    for (const v of [focused, ...fleet.filter((q) => q !== focused)]) {
      if (!reported(v)) continue;
      const position = xy(reported(v));
      const g = groups.find((g) => hit(position, g.pos, 27));
      if (g) g.rows.push(v);
      else groups.push({ rows: [v], pos: position });
    }
    const expanded = [];
    for (const { rows, pos } of groups.reverse()) {
      boat(rows[0]);
      if (
        rows.length === 1 ||
        pos[0] < 0 ||
        pos[1] < 0 ||
        pos[0] > w ||
        pos[1] > h
      )
        continue;
      const warning = rows.some((v) => v.faults.length || v.stale);
      for (const v of rows.slice(1))
        circle(xy(reported(v)), 2.8, ink, 1, "#c9dce5");
      const [x, y] = pos;
      const ids = rows.map((v) => v.id);
      let b = clusters.children[expanded.length];
      if (!b) {
        b = document.createElement("button");
        clusters.append(b);
      }
      b.dataset.tip =
        rows.map((v) => v.name).join(" · ") + " · zoom and select";
      b.ariaLabel = b.dataset.tip;
      b.textContent = rows.length;
      b.className = warning ? "warning" : "";
      b.onclick = () => selectGroup(ids);
      b.disabled = !!state.draft || !!state.review;
      b.style.left = Math.round(x + 14) + "px";
      b.style.top = Math.round(y + 5) + "px";
      expanded.push(b);
    }
    while (clusters.childElementCount > expanded.length)
      clusters.lastElementChild.remove();
  }
  function paint() {
    occupied = [];
    if (!A || !w || !h) return;
    mp = Math.max(pose[2] / w, (pose[2] === 7920 ? 3350 : pose[2] * 0.32) / h);
    background();
    plotter.flow({ line, xy, A, w, h, mp });
    for (const o of state.objects)
      if (o.id !== state.draft?.id)
        objectShape(o, false, o.id === state.selected);
    const focused = current();
    const target =
      state.draft || state.objects.find((o) => o.id === state.selected);
    const assignment = state.review;
    if (assignment?.marks) {
      for (const id of assignment.ids) {
        const point =
          panning?.marker === id && panning.moved
            ? hover
            : assignment.marks.get(id);
        if (!point) continue;
        const v = fleet.find((v) => v.id === id),
          q = assignment.preview?.results.find((q) => q.vessel_id === id);
        const color =
          q?.state === "rejected" || assignment.changed?.has(id)
            ? "#ff9270"
            : assignment.preview
              ? "#65e6cb"
              : "#ffcc6e";
        if (reported(v)) line([xy(reported(v)), xy(point)], color, 1.7, [6, 4]);
        objectShape(
          {
            name: v?.name || id,
            kind: assignment.command === "loiter" ? "Loiter" : "Objective",
            radius: assignment.args.radius_m,
            points: [point],
          },
          false,
          true,
        );
      }
    } else if (
      target?.kind !== "Hazard" &&
      target?.points.length &&
      (state.review || target?.kind === "Loiter") &&
      state.back === 0
    )
      for (const id of state.review?.ids || [state.focus]) {
        const v = fleet.find((v) => v.id === id);
        if (!v || blocked(v) || !reported(v)) continue;
        line(
          [xy(reported(v)), xy(target.points[0])],
          v.stale ? "#ffbb60" : "#66eae8",
          1.7,
          [6, 4],
        );
      }
    if (focused?.route?.length > 1 && !focused.stale)
      line(focused.route.map(xy), "#7fe2b5", 1.7, [4, 5]);
    const goal = plotter.report(focused).goal;
    if (goal?.kind === "Loiter" && goal.points.length && goal !== state.draft)
      objectShape(goal, false, true);
    if (state.draft && !assignment?.marks) objectShape(state.draft, true, true);
    plotter.start({ line, circle, label, xy, A, w, h, mp, tackLimit });
    vessels(focused);
    const len =
      [20, 50, 100, 200, 500, 1000, 2000, 5000]
        .filter((l) => l / mp < 112)
        .at(-1) || 20;
    const left = 18,
      right = left + len / mp;
    line(
      [
        [left, h - 51],
        [left, h - 46],
        [right, h - 46],
        [right, h - 51],
      ],
      "#d8eff3",
      1.4,
    );
    label(
      len >= 1000 ? len / 1000 + " km" : len + " m",
      left,
      h - 57,
      "#d8eff3",
      "12px Consolas",
      "left",
    );
    document.querySelector("#pos").textContent = geo(
      hover || reported(focused) || pose,
    );
    map.classList.toggle(
      "active",
      (!!state.draft && !state.review) || !!state.review?.placing,
    );
  }
  const eventPoint = (e) => {
    let r = map.getBoundingClientRect();
    return [e.clientX - r.left, e.clientY - r.top];
  };
  const hit = (a, b, span) => Math.hypot(a[0] - b[0], a[1] - b[1]) < span;
  function zoom(factor, p = [w / 2, h / 2]) {
    fitted = false;
    const before = en(p);
    const limit = Math.max(21500, pose[2]);
    pose[2] = Math.min(limit, Math.max(520, pose[2] * factor));
    paint();
    const after = en(p);
    pose[0] += before[0] - after[0];
    pose[1] += before[1] - after[1];
    paint();
  }
  function navigate(action, p) {
    fitted = action === "reset";
    if (action === "follow" && p) {
      pose = [p[0], p[1], state.span <= 300 ? 320 : 950];
    } else if (action === "weather" && w < 650) pose = [470, -700, 20200];
    else if (action === "all" || action === "weather")
      pose = [450, -680, 20200];
    else if (action === "in") zoom(0.64);
    else if (action === "out") zoom(1.45);
    else if (action === "focus" || action === "place") {
      pose[0] = p[0];
      pose[1] = p[1];
      pose[2] = Math.min(action === "place" ? 1200 : 4300, pose[2]);
    } else {
      const points = fleet.map(reported).filter(Boolean);
      if (points.length) {
        const X = points.map((p) => p[0]),
          Y = points.map((p) => p[1]);
        const x = Math.min(...X),
          y = Math.min(...Y),
          dx = Math.max(...X) - x,
          dy = Math.max(...Y) - y;
        pose = [
          x + dx / 2,
          y + dy / 2,
          // Fit every measured fix between tool rails, even on a resized dock.
          Math.max(
            1800,
            1.38 * Math.max(dx, (dy * w) / h),
            (dx * w) / Math.max(w * 0.46, w - 168),
            (dy * w) / Math.max(h * 0.5, h - 168),
          ),
        ];
      } else pose = [450, -680, 20200];
    }
    paint();
  }
  map.onwheel = (e) => {
    pan?.();
    e.preventDefault();
    zoom(Math.exp(Math.sign(e.deltaY) * 0.16), eventPoint(e));
  };
  map.oncontextmenu = (e) => {
    e.preventDefault();
    if (
      !draft ||
      state.back ||
      state.review ||
      !document.querySelector("#layer-menu").hidden
    )
      return;
    draft("Loiter");
    putPoint(en(eventPoint(e)));
  };
  map.onkeydown = (e) => {
    const d = {
      ArrowUp: [0, 1],
      ArrowDown: [0, -1],
      ArrowLeft: [-1, 0],
      ArrowRight: [1, 0],
    }[e.key];
    if (d) {
      pan?.();
      fitted = false;
      pose[0] += d[0] * 60 * mp;
      pose[1] += d[1] * 60 * mp;
      paint();
    }
    if (e.key === "+" || e.key === "=") navigate("in");
    if (e.key === "-") navigate("out");
    if (e.key === "Enter" && state.review?.placing)
      placeMark(state.review.placing, hover || en([w / 2, h / 2]));
    if (e.key === "Enter" && state.draft && !state.review)
      putPoint(hover || en([w / 2, h / 2]));
  };
  map.onpointerdown = (e) => {
    if (e.button !== 0 || !document.querySelector("#layer-menu").hidden) return;
    picker.hidden = true;
    const at = eventPoint(e);
    const node =
      state.draft && !state.review
        ? state.draft.points.findIndex((z) => hit(xy(z), at, 14))
        : -1;
    const r = state.review;
    const marker =
      r?.marks && !r.preview && !r.placing
        ? r.ids.find(
            (id) => r.marks.has(id) && hit(xy(r.marks.get(id)), at, 14),
          )
        : null;
    panning = { at, node, marker, origin: pose.slice(), moved: false };
    map.setPointerCapture(e.pointerId);
  };
  map.onpointermove = (e) => {
    const p = eventPoint(e);
    hover = en(p);
    document.querySelector("#pos").textContent = geo(hover);
    if (!panning) return;
    if (!hit(p, panning.at, 5)) {
      if (!panning.moved) pan?.();
      panning.moved = true;
    }
    if (panning.moved) {
      if (panning.marker) return paint();
      if (panning.node >= 0 && state.draft && !state.review)
        state.draft.points[panning.node] = hover;
      else {
        fitted = false;
        pose[0] = panning.origin[0] - (p[0] - panning.at[0]) * mp;
        pose[1] = panning.origin[1] + (p[1] - panning.at[1]) * mp;
        map.classList.add("dragging");
      }
      paint();
    }
  };
  map.onpointerleave = () => {
    hover = null;
  };
  map.onpointercancel = () => {
    panning = null;
    map.classList.remove("dragging");
  };
  map.onpointerup = (e) => {
    if (!panning) return;
    const { moved, node, marker } = panning;
    panning = null;
    map.classList.remove("dragging");
    const at = eventPoint(e);
    if (marker) return placeMark(marker, en(at));
    if (!moved && state.review?.placing)
      return placeMark(state.review.placing, en(at));
    if (moved) {
      if (node >= 0) render();
      return;
    }
    if (state.draft && !state.review) {
      if (node < 0) putPoint(en(at));
      return;
    }
    const group = fleet.filter(
      (v) => reported(v) && hit(xy(reported(v)), at, 20),
    );
    if (group.length > 1 && !state.review)
      return selectGroup(group.map((v) => v.id));
    const v = fleet
      .filter((v) => reported(v))
      .map((v) => ({ v, pt: xy(reported(v)) }))
      .map(({ v, pt }) => ({
        v,
        r: Math.hypot(...pt.map((q, i) => q - at[i])),
      }))
      .sort((a, b) => a.r - b.r)
      .find((q) => q.r < 19)?.v;
    if (v) return focusBoat(v.id);
    const obj = state.objects.find((o) => {
      const path = new Path2D();
      for (const [i, q] of o.points.entries()) {
        const p = xy(q);
        if (hit(p, at, 15)) return true;
        i ? path.lineTo(...p) : path.moveTo(...p);
      }
      return (
        o.points.length > 2 &&
        c.isPointInPath(path, at[0] * (map.width / w), at[1] * (map.height / h))
      );
    });
    if (obj) return openObject(obj.id);
    if (draft && !state.back && !state.review) {
      draft("Loiter");
      putPoint(en(at));
    }
  };
  return { init, paint, navigate, geo, xy, en };
}
