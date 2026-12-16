import React, { useMemo } from "react";
import { heaveSeries, heavePath } from "./heave.mjs";

// Both the saved trace and live browser app use simulation timestamps.
export function HeavePlot({ frames, cgZ, index, live = false, nowMs }) {
  const plot = useMemo(() => {
    const points = heaveSeries(frames, cgZ);
    const start = points[0].time;
    const span = Math.max(100, points.at(-1).now - start);
    const x = (t) => (370 * (t - start)) / span;
    const colors = { hull: "#76ead7", estimate: "#ffbd5f" };
    if (live) colors.surface = "#80d5ff";
    let scale = 0.01;
    for (const point of points) {
      for (const key in colors) {
        if (Number.isFinite(point[key]))
          scale = Math.max(scale, Math.abs(point[key]));
      }
    }
    const lines = Object.entries(colors).map(([key, color]) => (
      <path
        key={key}
        data-heave={key}
        d={heavePath(points, key, x, scale)}
        fill="none"
        stroke={color}
        strokeWidth="1.5"
      />
    ));
    return { points, scale, x, lines };
  }, [frames, cgZ, live]);
  const point = plot.points[index ?? plot.points.length - 1];
  const status = point.legacy
    ? "Legacy trace · validity unknown"
    : point.estimate === null
      ? "Estimate unavailable"
      : point.estimate.toFixed(3) +
        " m · " +
        ((nowMs ?? point.now) - point.time) +
        " ms old";
  return (
    <div className="plot">
      <div>
        Heave{live && " · last 15 s"}{" "}
        <b style={{ color: "#ffbd5f" }}>{status}</b>
      </div>
      <svg
        viewBox="0 0 370 86"
        aria-label="Vertical motion at the centre of gravity"
      >
        <path d="M0 43H370" stroke="#69848f" />
        {plot.lines}
        {!live && (
          <path d={"M" + plot.x(point.time) + " 0v86"} stroke="white" />
        )}
      </svg>
      <div>
        {live && <span style={{ color: "#80d5ff" }}>Surface · </span>}
        <span style={{ color: "#76ead7" }}>Hull</span> /{" "}
        <span style={{ color: "#ffbd5f" }}>Estimate</span> · ±
        {plot.scale.toFixed(3)} m
      </div>
    </div>
  );
}
