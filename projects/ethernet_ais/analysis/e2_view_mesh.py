"""Tessellate exposed E2 STEP bodies for the portable three.js viewer."""

import gmsh as g
import json
from pathlib import Path
import numpy as np

g.initialize()
g.option.setNumber("General.Terminal", 0)
m = g.model
o = m.occ
o.importShapes("projects/ethernet_ais/cad/E2/Left.step")
o.synchronize()
assert len(m.getEntities(3)) == 243
colors = {
    243: "#354358",
    214: "#8a98a6",
    215: "#dda447",
    232: "#e7a741",
    233: "#e9ecee",
    239: "#cc944c",
    240: "#17a5b6",
    241: "#17a5b6",
    242: "#596575",
}
for i in range(234, 239):
    colors[i] = "#ed9243"
for _, i in m.getEntities(3):
    a = o.getBoundingBox(3, i)
    if abs(a[5] - 31) < 0.2 and 70 < a[3] - a[0] < 80:
        colors[i] = "#53657b"
    if a[1] < -130 and i not in colors:
        colors[i] = "#212e40"
o.remove([(3, i) for _, i in m.getEntities(3) if i not in colors], recursive=True)
o.synchronize()
g.option.setNumber("Mesh.MeshSizeFromCurvature", 12)
g.option.setNumber("Mesh.MeshSizeMin", 0.45)
g.option.setNumber("Mesh.MeshSizeMax", 10)
m.mesh.generate(2)
tags, pos, _ = m.mesh.getNodes()
vertices = np.zeros((int(max(tags)) + 1, 3))
vertices[tags] = pos.reshape(-1, 3) - [60, -40, 20]
shapes = []
for _, i in m.getEntities(3):
    ids = np.concatenate(
        [
            m.mesh.getElementsByType(2, j)[1]
            for _, j in m.getBoundary([(3, i)], oriented=False)
        ]
    )
    index, faces = np.unique(ids, return_inverse=True)
    shapes.append(
        [i, colors[i], np.round(vertices[index], 3).flatten().tolist(), faces.tolist()]
    )
Path("build/analysis/ais/ethernet/choke/model.json").write_text(
    json.dumps(shapes, separators=(",", ":"))
)
print([(a[0], len(a[2]) // 3) for a in shapes])
g.finalize()
