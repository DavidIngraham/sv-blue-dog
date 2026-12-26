"""Time harmonic vector FEM with exp(+jwt), lengths in mm, impressed 1 A gap."""

import ngsolve as n
from netgen.read_gmsh import ReadGmsh
import numpy as np
from pathlib import Path
import sys, json

root = Path("build/analysis/ais/ethernet/fem")


def solve(key, f):
    """Compute complex port impedance and equivalent-current horizon directivity."""
    mesh = n.Mesh(ReadGmsh(str(root / (key + ".msh"))))
    k = 2 * np.pi * f / 299792.458
    z0 = 376.730313
    space = n.HCurl(mesh, order=0, dirichlet="pec", complex=True)
    u, v = space.TnT()
    wall = mesh.Boundaries("abc")
    gap = mesh.Materials("port")
    area = n.Integrate(1, mesh, definedon=gap) / 6
    print(key, mesh.ne, space.ndof, area, flush=True)
    a = n.BilinearForm(space, symmetric=True)
    a += (n.curl(u) * n.curl(v) - k * k * u * v) * n.dx
    a += 1j * k * u.Trace() * v.Trace() * n.ds("abc")
    b = n.LinearForm(space)
    b += -1j * k * z0 * v[1] / area * n.dx("port")
    E = n.GridFunction(space)
    a.Assemble()
    b.Assemble()
    E.vec.data = a.mat.Inverse(space.FreeDofs(), inverse="sparsecholesky") * b.vec
    z = -n.Integrate(E[1], mesh, definedon=gap) / area
    print("Z", z, flush=True)

    def integral(q):
        return n.Integrate(q, mesh, definedon=wall, element_wise=True).NumPy().copy()

    weights = integral(n.CF(1))
    sel = weights > 0

    def vector(q):
        return np.column_stack([integral(q[j])[sel] for j in range(3)])

    pos = vector(n.CF((n.x, n.y, n.z))) / weights[sel, None]
    et = E.Trace()
    a1 = vector(et)
    a2 = vector(n.Cross(n.specialcf.normal(3), et))
    power = integral(n.InnerProduct(et, et)).sum().real / z0
    theta, phi = np.meshgrid(np.arange(0, 181, 5), np.arange(0, 360, 5), indexing="ij")
    t, p = np.deg2rad(theta.flatten()), np.deg2rad(phi.flatten())
    r = np.stack([np.sin(t) * np.cos(p), np.cos(t), np.sin(t) * np.sin(p)], axis=1)
    vert = np.stack([np.cos(t) * np.cos(p), -np.sin(t), np.cos(t) * np.sin(p)], axis=1)
    pat = []
    for rr in np.array_split(r, 32):
        phase = np.exp(1j * k * rr @ pos.T)
        pat.append(phase @ a1 - np.cross(rr, phase @ a2))
    far = np.vstack(pat) * k / (4 * np.pi)
    far -= r * np.sum(far * r, axis=1)[:, None]
    total = (np.linalg.norm(far, axis=1) ** 2 / z0).reshape(theta.shape)
    co = (abs(np.sum(far * vert, axis=1)) ** 2 / z0).reshape(theta.shape)
    avg = (
        np.trapezoid(total.mean(1) * np.sin(np.deg2rad(theta[:, 0])), dx=np.pi / 36) / 2
    )
    horizon = 10 * np.log10(co[18] / avg)
    print(
        "balance",
        power / z.real,
        avg * 4 * np.pi / z.real,
        "horizon",
        min(horizon),
        max(horizon),
    )
    result = dict(
        f_MHz=f,
        version=n.__version__,
        ndof=space.ndof,
        ohm=[z.real, z.imag],
        flux=power / z.real,
        far=avg * 4 * np.pi / z.real,
        co_dBi=horizon.tolist(),
        total=(total / avg).tolist(),
        vertical=(co / avg).tolist(),
    )
    (root / (key + "-" + str(f) + ".json")).write_text(json.dumps(result))


if __name__ == "__main__":
    solve(sys.argv[1], float(sys.argv[2]))
