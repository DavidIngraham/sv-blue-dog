// Normalized chord coordinates shared by the mesh, plan and enlarged section.
// Each triple is [u, port ordinate, starboard ordinate] in body axes at zero trim.
export function profile(section) {
  if (section) return section.shape;
  return Array.from({ length: 33 }, (_, i) => {
    const u = i / 32,
      y = 0.056 * Math.sin(Math.PI * u) ** 0.65;
    return [u, y, -y];
  });
}
export function outline(points) {
  return [
    ...points.map(([x, y]) => [x, y]),
    ...points
      .slice()
      .reverse()
      .map(([x, , y]) => [x, y]),
  ];
}
// The geometry solver and aerodynamic moment use this same off-chord pivot.
export function mounted(section) {
  const offset = section?.installation?.shaftY ?? 0;
  return profile(section).map(([u, a, b]) => [u, a - offset, b - offset]);
}
export function dimensions(points) {
  return {
    camber: Math.max(...points.map(([, a, b]) => Math.abs(a + b) / 2)),
    thickness: Math.max(...points.map(([, a, b]) => a - b)),
  };
}
