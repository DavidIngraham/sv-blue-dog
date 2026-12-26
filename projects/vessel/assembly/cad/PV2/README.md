# PV2 removable deck lanes

[Edit PV2 in SolidCraft](PV2.sc) · [Installed vessel](../../candidates/reference/cad/README.md) · [STEP exchange](PV2.step) · [Checked geometry and material](comparison.json)

Each lane holds six independently removable 130 × 86 × 2 mm sections. Each section has twelve 125 × 6.25 mm strips of silicon with 0.5 mm gaps, 2.5 mm end margins and 2.75 mm side margins. In order from the deck the laminate has a 1.15 mm support, 0.20 mm bond, 0.05 mm buried interconnect, 0.18 mm silicon and 0.42 mm protective face. The 240 native bodies include four taps per section for three bypass groups. Check cell breakage, sealing, lead exits, thermal cycling, post clearance and hatch access on a full-size coupon. Remove the lane above each covered hatch before service.

For routine access, isolate and cover the array ashore. Remove an entire supported six-panel lane as described in the [service sequence](../../candidates/reference/cad/README.md#service-sequence). The [bridge and captured hardware](../../candidates/reference/cad/Access.sc) lift the laminate clear of separate pressure covers. Keep the individual sections attached until the lane is on a bench.

The [energy comparison](../../../../../docs/energy.md) assumes twelve independently protected strings on one tracker. The eight-input PD1 layout needs a revised combiner. The exposed taps still need 36 protected groups, connectors and a sealed harness. Do not parallel unprotected cut cells into existing inputs.

Regenerate with `uv run python -m projects.vessel.assembly.analysis.pv2` after model preparation, then rebuild the assembled vessel.
