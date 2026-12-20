// Optional sealed K1 trial. The two tail bodies in the full CAD mesh are
// replaced once, before a worker or scene can reference the assembly.
// The operator has a separate CAD-only projection and receives no solver data.
import { sha256 } from "../display.js";

function requireMatch(ok) {
  if (!ok) throw Error("Mismatched sealed-blank assembly");
}

export function replaceTail([xyz, faces, parts], { mesh, removed }) {
  const pending = new Set(removed);
  requireMatch(pending.size === 2 && pending.has("Lab cover") && pending.has("Optical probe"));
  const mapping = new Int32Array(xyz.length/3).fill(-1);
  const points = [], triangles = [], bodies = [];
  let cursor = 0;
  for (const part of parts) {
    const [name, count] = part;
    if (!pending.delete(name)) {
      requireMatch(!removed.includes(name) && name !== "K1 blank");
      bodies.push(part);
      for (let j=cursor; j<cursor+count; j++) {
        mapping[j] = points.length/3;
        points.push(xyz[3*j], xyz[3*j+1], xyz[3*j+2]);
      }
    }
    cursor += count;
  }
  requireMatch(cursor*3 === xyz.length && !pending.size);
  for (let i=0; i<faces.length; i+=3) {
    const a=mapping[faces[i]], b=mapping[faces[i+1]], c=mapping[faces[i+2]];
    if (a===-1 && b===-1 && c===-1) continue;
    requireMatch(a>=0 && b>=0 && c>=0);
    triangles.push(a,b,c);
  }
  const first = points.length/3, n = mesh.points.length/3;
  requireMatch(mesh.name === "K1 blank" && n>0 && Number.isInteger(n));
  bodies.push([mesh.name, n, mesh.color]);
  for (const q of mesh.points) points.push(q);
  for (const i of mesh.faces) {
    requireMatch(Number.isInteger(i) && i>=0 && i<n);
    triangles.push(first+i);
  }
  return [points,triangles,bodies];
}

export async function install(data) {
  const response = await fetch(new URL("./platform.json",import.meta.url), {
    mode:"same-origin", credentials:"omit", cache:"no-store",
  });
  if (!response.ok) throw Error("Missing sealed-blank package");
  const raw = await response.arrayBuffer();
  requireMatch((await sha256(raw)) === data.platform_sha256);
  const kit = JSON.parse(new TextDecoder().decode(raw));
  requireMatch(kit.index===data.index && Object.keys(kit.jobs).length === Object.keys(data.jobs).length);
  for (const name of Object.keys(data.jobs)) {
    const job=kit.jobs[name], loaded=data.jobs[name];
    requireMatch(job?.sea.installed.identity==="SC-01-PV2-960-BLANK" &&
      job.integrated.lab==="SEALED-BLANK" && job.integrated.payloadW===0 &&
      job.sea.installed.ledgerSha256===kit.pose.ledger &&
      kit.service[name].profile==="platform" && !kit.service[name].qualified &&
      loaded.sea.installed.identity==="SC-01-PV2-960");
  }
  const assembly = data.renderer.production;
  assembly.roots.K1 = replaceTail(assembly.roots.K1, kit);
  // The proxy is CAD geometry only. The installed mass and trim come from
  // the solver load, never the gross unprovisioned CAD assembly.
  const { face, feed, bodies } = assembly.normal;
  assembly.normal = {face, feed, bodies:bodies-1};
  data.jobs=kit.jobs;
  data.service=kit.service;
}
