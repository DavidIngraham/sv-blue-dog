# SC-01 vehicle fit assembly

[Vehicle STEP](SC01.step) · [Dimensions and source hashes](assembly.json) · [Assembly generator](../../analysis/prototype.py)

Millimetres, forward / port / up. The neutral roots in order are K1 displacement and keel, the K1-C1 chassis study, [PV2](../PV2/README.md), the crescent wing, spar, [W1G reference head](../../../wind/cad/W1G/README.md), rudder and stock. The chassis includes clearance reserves inside the closed displacement solid. Do not total solid masses or print the displacement body. The 6 mm root gap, 12 mm rudder thickness and 10 mm stock diameter are fit assumptions. The spar ends at the cropped W1G tube. The stock-tube DFM alternative needs a separate joint check.

After regenerating PV2, install the isolated exchange tool with `uv pip install --target .tools/cad-export cadquery-ocp-novtk==7.9.3.1.1`. Include that directory on PYTHONPATH when running `uv run python -m projects.hull.analysis.prototype`. The exporter reopens each STEP root, checks extents and tessellates it. Surface coordinates are in 0.01 mm units. The native and browser models use the reopened panel bounds for moving shade. Hydrodynamic forces remain reduced-order estimates. The analytical wing span includes the root clearance.

This assembly establishes geometry for simulation. Laminate wiring, structural attachment, seams, wet sealing, interference across full travel, finished mass and production tolerances remain open.
