"""Isolated OpenVSP process. Solve paired thick surfaces for a frozen shape plan.

Invoke via the sailing CLI. Keep the VSP Python distribution separate from
OpenSysML. Save each sweep, geometry and solver log under the run directory.
"""

import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from .polar_grid import run_case
from .vsp_runtime import VSP_ROOT, load_vsp


def solve(folder, offset, stride):
    """Consume plan.json once. Only advertise the grid after all results passed."""
    plan = json.loads((folder / "plan.json").read_text())
    v = load_vsp()
    if not v.CheckForVSPAERO(str(VSP_ROOT)) or "3.54.0" not in v.GetVSPVersion():
        raise RuntimeError("Expected the project's OpenVSP 3.54.0 installation")
    rows = []
    for k, panel in enumerate(plan["panels"]):
        if k % stride != offset:
            continue
        for level, (mesh, wake) in enumerate(plan["settings"]):
            for reverse in (False, True):
                dest = folder / f"p{k:02}-{level}-{int(reverse)}"
                r = run_case(
                    panel["aspect"],
                    panel["scale"],
                    mesh,
                    reverse,
                    wake_iterations=wake,
                    panel=panel,
                    directory=dest,
                )
                values = r["values"]
                if (
                    not np.allclose(values["Alpha"], np.arange(-12, 17, 4))
                    or min(values["CDiw"]) < 0
                    or values["CLtot"][5] <= values["CLtot"][2]
                ):
                    raise ValueError((dest, values))
                r.update(index=k, level=level)
                rows.append(r)
                print(dest, values, flush=True)
                (dest / "polar.json").write_text(json.dumps(r, allow_nan=False))
    result = dict(
        plan=plan,
        solver=hashlib.sha256((VSP_ROOT / "vspaero.exe").read_bytes()).hexdigest(),
        rows=rows,
    )
    (folder / f"polars-{offset}.json").write_text(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    solve(Path(sys.argv[1]).resolve(), int(sys.argv[2]), int(sys.argv[3]))
