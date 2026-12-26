# E2 | Exterior finite-element study

[Pattern](pattern.png) · [Mesh and boundary checks](convergence.csv) · [Horizon samples](horizon.csv) · [Source and mesh fingerprints](hashes.json) · [Installation](../README.md)

**Keep the ten-turn prototype and test a nine-turn control.** Optimize the minimum vertically polarized horizon response across both channels and all azimuths. At equal 0.75 mesh scale, the nine-turn coil improves that minimum by only 0.06 dB on each channel. Changing mesh scale from 0.75 to 0.55 on the ten-turn coil changes the minimum by 0.42 dB. Neither coil has a demonstrated advantage. The left side is strongest in these runs. The exact bearing of the broad low sector on the harness side moves with refinement.

![Horizon and elevation cuts](pattern.png)

The 1.5 m radius model gives a vertical horizon range of −2.35 to −0.93 dBi at 161.975 MHz and −2.34 to −0.92 dBi at 162.025 MHz. The 0.95 m radius finer mesh gives −2.72 to −1.36 and −2.71 to −1.35 dBi. The roughly 1.4 dB variation around the horizon is more stable than the absolute level. The elevation cut includes both polarizations. Its tilt is consistent with strong radiation from the bent shield. Power sent into horizontal polarization or steep elevation angles contributes less to reception of upright ship antennas near the horizon.

## What was solved

Gmsh 4.15.2 reads the E2 closed STEP assembly, checks the 243-solid revision and selects the flange, jack, plug, straight wire sections, bond and harness. The shell becomes a continuous 100 × 100 × 40 mm perfect conductor. In that limit, exterior radiation from the impressed feed is independent of the shield can, PCB and internal coax. They are excluded from the field solve. Hatch gaps, connector apertures, finite coating impedance, radio emissions, carrier dielectric and radome are open uncertainties. The 4 mm CAD jacket is treated as a 4 mm conductor with an open far end. The previous [wire screen](../../RF/harness/README.md) assumed a smaller effective shield radius in its nominal case.

The exported swept coil and its end joints did not form a single connected radiator after CAD union. Rebuild the helix on a 10 mm radius over 56 mm with 12 stations per turn, hexagonal 1 mm circumscribed wire diameter and 0.84 mm radius joint blends. The retained production-study meshes use this approximation. A preliminary spline mesh with inadequate local refinement gave an implausible input impedance and is excluded. Refining the tetrahedra does not remove the faceting error.

NGSolve 6.2.2608 solves the complex curl-curl equation with lowest-order edge elements, a uniform 1 A impressed current through the 6 mm gap, and a first-order absorbing spherical boundary. Equivalent electric and magnetic surface currents on that sphere give the far field by triangle integration with centroid phase. Each 5° grid is normalized by the spherical mean of total radiation. Azimuth starts right, then hatch, left and rear. Polar angle starts upward. JSON arrays are polar angle by azimuth in linear units, with a separate vertical horizon vector in dBi.

## Confidence and next decision

A separate 866 mm tip-to-tip dipole with a 6 mm gap gives about 2.15 dBi broadside at 162 MHz. The integrated outward boundary flux agrees with input power, but the independently integrated far field exceeds input power by about 9% at 0.95 m radius. Moving the boundary to 1.5 m reduces the discrepancy to about 2.1% low. The larger sphere changes the ten-turn minimum by about 0.055 dB at scale 0.75. These are numerical checks only. No conductor, dielectric or matching losses are included. Do not multiply these results by the previous efficiency estimate without reconciling shield geometry, losses and feed models.

At 161.975 MHz the 0.95 m ten-turn runs give about 38−j55, 23+j28 and 17−j3 ohms with successive refinement. The 1.5 m run gives 26+j33 ohms. Feed impedance is unconverged. Retain the bench tuning pads. Before changing the match, refine the gap, round-wire cross section and turn geometry independently, repeat at higher element order or with a perfectly matched layer, and measure installed impedance with a calibrated VNA.

The next useful physical inputs are the actual shield diameter, remote termination and connected chassis, braid and flange bond impedance, and hatch contact continuity. Hold the 200 + 300 mm routing fixed. Measure shield current and compare both coils against a vertical reference in 15° azimuth steps on both channels, including modest pitch and roll. Repeat with the remote equipment powered and quiet. For leakage and desensitization, include actual apertures and measured noise sources in a separate model.

## Reproduce

From the repository root use Python 3.12 in a separate environment with gmsh 4.15.2, ngsolve 6.2.2608, netgen-mesher 6.2.2608, netgen-occt 7.8.1, ngsolve-openblas 0.3.33 and numpy 2.5.5. The retained archive contains MSH2 meshes and solved JSON files under build/analysis/ais/ethernet/fem. Reuse them for exact mesh comparisons because parallel remeshing can vary. Run the following in PowerShell after setting $py to the environment's python.exe. The final plot uses the project environment with Matplotlib.

    foreach ($key in 'dipole1.0','dipole0.75','test1.0','facets1.0','facets0.75','facets0.55','wide0.75','nine1.0','nine0.75') {
        $case = $key -replace '[0-9.]+$',''
        $scale = $key.Substring($case.Length)
        & $py -m projects.ethernet_ais.analysis.e2_mesh $case $scale
        if ($LASTEXITCODE) { throw $key }
        $freq = if ($case -in 'dipole','test') { 162 } else { 161.975,162.025 }
        foreach ($f in $freq) {
            & $py -m projects.ethernet_ais.analysis.e2_fem $key $f
            if ($LASTEXITCODE) { throw $key }
        }
    }
    .venv/Scripts/python.exe -m projects.ethernet_ais.analysis.e2_pattern

See the [Gmsh manual](https://gmsh.info/doc/texinfo/gmsh.html), [NGSolve Maxwell example](https://docu.ngsolve.org/test/i-tutorials/unit-2.4-Maxwell/Maxwellevp.html) and [Palace antenna benchmark](https://awslabs.github.io/palace/v0.16.0/examples/antenna/) for an independent solver path.
