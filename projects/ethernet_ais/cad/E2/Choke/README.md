# E2 | Common-mode choke and installed far field

[Rotate the three assemblies offline](patterns.html) · [Vertical view](vertical.png) · [Direct solutions](direct.csv) · [Ten turns](screen10.csv) · [Twelve turns](screen12.csv) · [FEM baseline](../FEM/README.md)

![Realized far fields after individual matching](patterns.png)

## Decision

Keep the ten-turn unchoked E2 as the hardware control. Reserve room for a removable choke on the rise around 35 mm above the shell and a twelve-turn trial radiator. The high-impedance target steers radiation toward useful vertical horizon coverage. A typical-sized lossy suppression impedance in this position can instead dissipate most of the accepted power. No choke has been qualified or added to the BOM.

Both channels and all sampled bearings enter the minimum realized vertical gain. Radiation efficiency includes bronze, terminal and choke dissipation. Total efficiency also includes mismatch and matching component loss at the 50 ohm antenna interface. The same network serves both channels within a case. Each row has its own rematch. The last column instead fixes 24 nH series and 24 pF shunt. All loads below specify magnitude and phase of series common-mode impedance at 162 MHz.

| Turns | Centre from exit | Load | Min dBi | Radiation | Total | Total with fixed network |
|---|---:|---:|---:|---:|---:|---:|
|10|none|0|−4.43|84.8%|81.9%|78.0%|
|10|25 mm|125 Ω ∠15°|−11.38|12.5%|11.0%|3.6%|
|10|35 mm|2 kΩ ∠75°|−1.48|66.0%|50.1%|2.1%|
|12|none|0|−5.40|74.6%|73.0%|2.5%|
|12|35 mm|1 kΩ ∠75°|−1.15|55.2%|54.2%|51.0%|
|12|35 mm|2 kΩ ∠30°|−2.11|44.2%|44.1%|32.3%|
|12|35 mm|2 kΩ ∠75°|−0.70|60.0%|59.5%|46.2%|

The selected screen point is 518 + j1932 Ω. Minimum gain improves 3.73 dB while total efficiency falls 22.45 percentage points. Peak harness current falls from 1.30 to 0.10 times feed current. The model assigns about 14% of accepted power to the choke in the selected case, versus 85% in the 125 Ω example. The baseline radiates strongly through the horizontal cable, including polarization and elevation angles that contribute little to vertical reception at the horizon.

![Sensitivity to centre position and load](trade.png)

The best point lies at both the magnitude and phase bounds. It is a target, not a global optimum. At 15, 25, 35 and 45 mm the twelve-turn target gives −0.72 to −0.70 dBi. Do not assign a tight placement tolerance. A 10 kΩ ∠30° diagnostic at 25 mm gives −0.66 dBi. The fixed-network optimum differs from the rematched optimum. With ten turns at 35 mm, adding the high impedance and leaving the original match gives −15.32 dBi.

The [Fair-Rite round core catalogue, p. 79](https://www.fair-rite.com/wp-content/uploads/2023/05/Fair-Rite_Catalog_17th_Edition.pdf#page=79) lists 2643480102 at 121 Ω at 100 MHz and 145 Ω at 250 MHz, and 2643480002 at 236 and 233 Ω respectively. These magnitudes motivate comparison ranges only. The simulated phases are assumptions. Neither is a verified 162 MHz model. A 2 kΩ mostly inductive impedance may be impractical with a single sleeve, and a long stack would invalidate the point-load approximation. Across 100–300 Ω and 0–45° the best rematched option on either coil was weaker than the unchoked control.

## Calculation and limits

The [E2 assembly](../Left.step) provides the rendering. NEC2C solves a wire grid enclosure and bonded 2 mm effective shield radius, 200 mm up then 300 mm away from the hatch, open at the far end. The antenna axis is 12 mm from the left and the harness 6 mm from the right. The coil uses 1 mm phosphor bronze with a 20 mm mean diameter and 56 mm span for all turn counts. The [earlier harness](../../RF/harness/README.md) used a 1 mm nominal shield radius. The prior FEM study used a 2 mm idealized conductor. Its far fields are independent evidence for the unchoked pattern only. This study does not solve the ferrite volume, nonlinear material, internal currents, harness electronics, finite coating or seams.

For each winding, solve a 1 V antenna excitation and a separate 1 V excitation at each candidate harness segment. Combine the complex currents and fields with secondary voltage −Z I₀/(1 + Z I₁), where both currents are measured at the load segment. Integrate total field power over the sphere. Use squared segment currents to estimate skin loss with twice the isolated-wire loss on the coil, plus 0.15 Ω terminal resistance. Add R|I|² for the core on the same current convention. Fit a series reactance and input shunt susceptance for minimum two-channel efficiency with Q45 inductors and Q500 capacitors. Rank those fits by the lower of all vertical realized gains at the horizon. The fit is constrained to this network topology.

The grid comprises 46 locations × 15 magnitudes × 6 phases × 2 windings, plus two controls. Arclength is measured from the shell, with the bend at 200 mm. The screen samples every 10° and the 77 direct LD4 runs every 5°. For overlapping cases minimum gain agreed within 0.008 dB. Maximum direct integrated power discrepancy was 0.136 dB. The 35 mm target changes by less than 0.02 dB after independent rematching for finer coil segmentation or 1 mm shield radius. The corresponding fixed network efficiency varies from 27 to 48%. This is a screening result. No production matching values follow from it.

The viewer uses a common clipped dBi radius and color scale. Drag and zoom are synchronized. The dark ring follows the selected polarization at the horizon. The numeric minimum always refers to vertical polarization. The external STEP solids are tessellated with Gmsh and each winding is drawn parametrically. The core is a location marker. Field JSON stores linear realized gains ordered by channel, azimuth from right toward hatch, polar angle from up, then theta and phi polarization.

## Verify and reproduce

Measure complex common-mode impedance on the actual complete bundle using a de-embedded fixture at both AIS frequencies. Preserve the circumferential shell bond. Measure input impedance, current along the braid, and vertical reception around the enclosure with the remote unit attached. Test the unchoked and choked builds at identical delivered input, before and after matching. Repeat with the final bend and equipment powered. Use chamber integration or a calibrated efficiency method separately from the horizon comparison.

Run from the workspace root with the existing WSL NEC2C binary and Python environments. The basis and direct steps regenerate solver files. The viewer uses the local three.js and Playwright dependencies under projects/simulation/replay and headless Edge to capture previews.

    .venv/Scripts/python.exe -m projects.ethernet_ais.analysis.e2_choke basis direct sweep report
    build/analysis/ais/ethernet/fem-env/Scripts/python.exe -m projects.ethernet_ais.analysis.e2_view_mesh
    node projects/ethernet_ais/analysis/e2_scene.cjs
