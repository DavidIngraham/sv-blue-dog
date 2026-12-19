# Choosing a marine simulation environment

**Historical study** · [Scope](../../archive.md) · [Current science mission](../../index.md)

**Study date: 5 December 2026 (Pacific)** · [Mission simulation](../mission-simulation.md) · [Current assessment](../current-assessment.md)

Can a purpose-built simulator support both control development and useful camera-based avoidance evaluation? The questions need separate evidence. A controller needs repeatable forces, observations, timing and actuator response. A detector needs representative target appearance, water backgrounds and occlusion. An attractive water scene establishes neither capability by itself.

I retain the current model's Rust simulation services, React interface and C++ rendering boundary. The [native trade](../../../models/analyses/simulator-trade.sysml) compares complete applications and renderer integrations against that direction. It recommends one authoritative simulation core and staged renderer experiments. It does **not** select a renderer. A complete Three.js application and a Rust/wgpu rendering implementation remain useful alternatives, but both require a disposition of the existing language allocation before adoption.

The [NR-01 control trial](../simulation-studies.md#can-sailing-control-preserve-sampling-coverage) runs the same Rust simulation and controller natively and in WebAssembly. The [browser comparison](../../../projects/sailing/analysis/browser.md) uses React and Three.js for interactive review of the shared JONSWAP field. The browser build packages native model outputs as inputs. Neither the OpenSysML authoring service nor generated C runs in that page. The IC-01 Hatchery camera experiment and C++ sensor backend remain open.

## What Blue Dog already supplies

| Responsibility | Existing source and capability | Limit for this study |
| --- | --- | --- |
| Vessel and installation inputs | [IC-01](../../../models/archive/gorge/ic01.sysml), selected equipment and recovery configurations | Configuration-owned estimates; no accepted dynamic coefficients or completed installation |
| Steady sailing and appendages | [Sailing equations](../../../models/libraries/marine/sailing.sysml), [appendages](../../../models/libraries/marine/appendages.sysml), VPP/numerical search | A steady equilibrium does not identify transient surge, yaw or roll response |
| Hydrostatics and mass | [Hydrostatics](../../../models/libraries/marine/hydrostatics.sysml), [mass](../../../models/libraries/mechanics/mass.sysml), external geometry reductions | Full inertia, damping, added mass and distributed excitation need identified inputs |
| Wind and wave screens | [Surface calculations](../../../models/libraries/marine/surface.sysml), [wave performance](../../../models/libraries/marine/wave-performance.sysml), [surface execution](../../../models/analyses/surface-execution.sysml) | Fetch/sea memory, deep-water orbital motion, response/clearance and resistance screens are not a complete phase-resolved geographic water field |
| Continuous numerical studies | Python environment, motion, mission, guidance and encounter tools | Existing mission studies do not run the complete production Rust firmware or camera pipeline |
| Numerical execution | Pinned native OpenSysML; selected equations exported as C by [the declared build configuration](../../../pyproject.toml) | C availability does not establish WebAssembly portability or permit independent equation implementations |
| Firmware and sensor simulation | [Simulator architecture](../../../models/verification-system/architecture.sysml), typed interfaces and planned verification | These are proposed contracts, not implemented rendering, firmware integration or qualified sensor realism |

The study extends SIM-001–SIM-021 rather than creating a second simulator specification. SIM-022–SIM-029 add shared environmental fields, wave realization, geographic pedigree, synchronized sensor truth, dynamics admission, renderer interchange, programmatic operation and numerical portability. Their [verification objectives](../../../models/verification-system/environment-verification.sysml) are planned and inconclusive. No satisfaction assertion is added for an unbuilt capability.

## What the foiling applications establish

The [original application](https://usedwatersports.com/downwind-sim), [Hatchery](https://usedwatersports.com/downwind-sim/hood-river/) and [Hawaii](https://usedwatersports.com/downwind-sim/hawaii/) loaded in the browser. The original page explicitly identifies Three.js. The Hatchery loading script describes a WebGL 2 requirement. Observed delivered resources include JavaScript modules and a GLB rider asset. Those are implementation observations, with a narrower scope than a physics audit.

| Finding | Observed source | Conclusion |
| --- | --- | --- |
| Three.js application | Original page's own description | Confirmed author statement; exact library version not recovered |
| WebGL 2 expectation | Hatchery inline loading script | Confirmed startup diagnostic; shader pipeline not inspected |
| Modular client application | Hatchery `index-CFMXxsyn.js`, `input-BWT3bM97.js`, `tune-rfMEEUpQ.js`, `frames-Bn39sdZf.js` | Delivered module inventory confirmed; language before bundling is unknown |
| Separate water/field modules | `water-CDntlWWO.js`, `waveUniforms-BNjMK1Ou.js`, `field-m4Zbzs15.js` | Names suggest a useful separation; they do not prove shared physical/rendered waves |
| Terrain module | `terrain-CDFqxF1l.js` | Geographic fidelity, data source, scale, datum, shoreline and depth remain unknown |
| Hawaii implementation | `index-D7IQX6ei.js`, `field-BOQGrAGL.js`, `terrain-B7erPZHx.js`, `panorama.worker-D_juIXDZ.js`, `cover.worker-Bqg_3lKK.js` | Distinct modules and workers observed; their algorithms were not inspected |
| Asset | Hatchery `characters/man-foiler.glb` | A runtime asset was requested; origin and redistribution rights unknown |
| Source availability and license | Inspected page links and a focused public search | No applicable repository or license established; treat application code/assets as proprietary |

**Source-level reverse engineering is incomplete.** Direct HTTP from this execution environment failed DNS resolution. The web reader could not retrieve the deployed JavaScript, and the browser's asset exporter rejected scripts. No bundle bytes, source maps, shader compilation traces or original TypeScript were recovered. The [acquisition procedure](../../../projects/sailing/architecture/acquire_reference.py) can collect the actual linked resources and discovered imports/source maps in an environment with HTTP access, retaining checksums and failures without adding them to production code.

Consequently, reported JONSWAP initialization is **unverified**. Directional spreading, phase randomization, dispersion, finite depth, current/fetch interaction, interference/groups, orbital velocities, vehicle force models, water displacement/normals, foam/reflections, integration steps and performance optimizations all remain unresolved. No file/function/equation-level finding is claimed for those subjects. No WASM resource was observed in the inspected initial asset inventories; that is not proof the applications never use WASM. The browser demonstration supports investigating a lightweight renderer; it does not supply Blue Dog physics, throughput or perception-transfer evidence.

## A shared field with explicit validity

The [environmental contract](../../../models/verification-system/environment.sysml) gives physical queries and rendering the same immutable realization: spectrum definition, realized component coefficients, random-generator identity, geographic manifest, clock origin and coverage. Rust owns the field; a renderer receives coefficients with each identified snapshot. Arbitrary queries return elevation, gradient/normal, orbital velocity, declared fluid acceleration, current, depth and wind in one local east-north-up frame. Missing depth, dry land, out-of-time queries and unsupported physics are explicit outcomes. Mean current and orbital velocity stay separate.

JONSWAP is a candidate spectral shape for developing wind sea, grounded in [Hasselmann et al.'s 1973 report](https://airsea.ucsd.edu/wp-content/uploads/sites/10/2019/10/Jonswap-Hasselmann1973.pdf). It is not a complete river-wave solver. A normalized directional spectrum and coherent component phases can represent interference and groups without inventing individual moving bump objects. Finite-depth dispersion and the [TMA spectral modification of Bouws et al.](https://doi.org/10.1029/JC090iC01p00975) address different parts of the model. Neither alone resolves spatial refraction, breaking or current blocking.

| Approach | Useful property | Cost or failure to investigate |
| --- | --- | --- |
| Direct directional component sum | Continuous arbitrary-position queries, derivatives and shared CPU/GPU coefficients; begin with tens to hundreds of components | Component-count convergence, narrow-band recurrences and repeated per-point trigonometry; sufficient fidelity is unmeasured |
| Gerstner displacement | Sharper rendered crests from horizontal as well as vertical displacement | World-position inversion and consistent normals/velocities; visual steepness cannot become unvalidated orbital loads or breaking |
| Spectral fast Fourier transform (FFT) | Efficient dense regular-grid updates and broad spectra | Grid/cascade boundaries, periodicity, interpolation, memory and CPU/GPU parity; unnecessary GPU readback can couple plant speed to rendering |

[GPU Gems' water chapter](https://developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/chapter-1-effective-water-simulation-physical-models) provides a graphics reference for component sums, Gerstner geometry and finer normal detail. It explicitly distinguishes convincing rendering from rigorous physical simulation. The initial recommendation is to benchmark a directional component sum against the intended query density. It is a proposed method, not a verified implementation or a claim that FFT is too expensive.

Intrinsic wave frequency must be distinguished from frequency in the ground frame and from the vessel's encounter frequency. For a uniform current, a consistent Doppler transformation is possible; varying depth/current requires additional propagation assumptions and validity checks. Fetch-limited inputs need evidence for effective fetch and growth conditions. Local wind sea and remote swell need separate systems and random streams. Changing weather must not regenerate unrelated phases each frame.

High-frequency visual detail may be inexpensive to omit from hull loads while still controlling glint, whitecaps and whether a low object is visible. Rendering and dynamics fidelity therefore have separate admission statements. The CPU physical loop must not depend on synchronous GPU water readback. A heaving/rolling camera follows achieved vessel attitude; prescribing wave-following camera motion is a distinct test hypothesis.

## Geography and transient vessel response

The Hatchery is a relevant scene candidate, alongside a sheltered basin, coastal water and offshore swell. It is not the adopted Gorge course. Reuse existing chart/course assets where applicable, then verify a local patch with control points. Separate land elevation, bathymetry, shoreline collision geometry, imagery and wind/current fields. [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) and [NOAA Digital Coast](https://coast.noaa.gov/digitalcoast/data/) are candidate discovery sources, not evidence of a complete licensed Hatchery dataset. Inspect each selected product's accuracy, vertical datum, coverage and rights. Existing imagery credits do not grant permission to redistribute arbitrary map tiles. Offline runs need an archived manifest and must fail clearly on missing required data.

Dynamics fidelity follows the question:

1. Use the configured VPP for equilibrium sailing and performance consistency.
2. Add surge, sway and yaw to study achieved course changes and actuator response.
3. Add identified roll response when heel and camera horizon motion affect the question.
4. Add six-degree-of-freedom motion when coupled heave/pitch/roll loads justify it.
5. Add distributed buoyancy and surface loads when hull/wave scale, immersion or casualty behavior requires them.

Each step needs mass distribution/inertia, added mass, damping, restoring, sail/keel/rudder loads, actuator delay/limits and wave excitation appropriate to its domain. The existing deep-water orbital calculation is reusable within that domain; shallow water needs its own extension and independent references. Blue Dog is a displacement sailing vessel with a rig, appendages and different inertia/restoring behavior. Hydrofoil lift control, rider pumping, artificial stabilization or game energy boosts cannot be transferred. A game engine's generic rigid-body solver supplies neither hydrodynamic coefficients nor validated sailing response.

## Comparing the complete architectures

```sysml-report BlueDogSimulationDocuments::TechnologyAlternatives
```

Three.js offers a source-oriented browser application, custom GLSL and HTML engineering controls. Its [WebGLRenderer documentation](https://threejs.org/docs/pages/WebGLRenderer) establishes WebGL 2, render targets and asynchronous pixel readback. Useful synthetic outputs still need explicit passes and synchronization. Water, lighting, assets, optics and label correctness remain application work. Playwright can automate scenarios and capture inspection images; screenshots alone do not establish metric sensor products. WebGPU/TSL/WGSL is a separate migration and qualification task, not automatic compatibility with custom GLSL.

Unreal supplies a much larger scene, asset and rendering environment. Epic documents [command-line Movie Render Queue execution](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-command-line-rendering-with-move-render-queue-in-unreal-engine) and [render passes](https://dev.epicgames.com/documentation/en-us/unreal-engine/cinematic-render-passes-in-unreal-engine), including important object-ID and temporal limitations. An offline cinematic queue does not establish a synchronized firmware sensor loop or all required outputs in a packaged application. Retain the Rust plant and clock outside engine physics; assess terrain/water integration, warmup, output formats and deployment with a slice. Review the chosen use against Epic's [current EULA](https://www.unrealengine.com/eula/unreal) and each asset license before adopting it; this study assigns no blanket free-use entitlement or cost figure.

A custom Vulkan backend gives C++ control of resources, render passes and offscreen output. It also makes the project responsible for asset import, materials, atmosphere, water, terrain, diagnostics and driver behavior. [Khronos' tooling guide](https://docs.vulkan.org/guide/latest/development_tools.html) describes validation support; validation layers do not create a renderer or prove its throughput. Rust/wgpu is a separate alternative: [wgpu](https://wgpu.rs/doc/wgpu/) abstracts several native and browser backends, but remains a graphics API rather than a marine simulator. It changes the retained C++ rendering allocation. For C++, assess thin abstractions separately from raw Vulkan when measuring implementation cost.

The hybrid alternative retains one Rust physics/firmware core, economical headless campaigns and a versioned C++ sensor-rendering adapter. A Three.js review viewer could display the same snapshots without controlling the physical world. Adding an Unreal or custom backend later still costs schema, asset, calibration and parity work. I would implement one renderer first and add another only for an identified evidence gap. Unity remains a context alternative because of the earlier engine discussion; no Unity baseline was found in the inspected Blue Dog model, and no version-specific Unity prototype or license assessment is credited here.

## Decision method and current result

The six noncompensable evidence groups are model authority, actual firmware/truth isolation, time/replay/reset, intended-use credibility, unattended/offline operation, and code/asset/data rights. Retaining the owner's implementation direction is a separate constraint. A high rendering score cannot compensate for failure in any group.

```sysml-report BlueDogSimulationDocuments::TechnologyCriteria
```

The native model defines score anchors from 0 (demonstrated unusable) to 4 (campaign demonstrated with measured deployment/maintenance margin). Missing evidence is the interval **[0, 4]**, not an average score. Controls weights emphasize dynamics, model reuse, deterministic timing and accelerated headless execution. Perception weights emphasize image validity, sensor products and geographic context. Both profiles total 100; these are provisional priorities for investigation, not approved quantitative stakeholder preferences. Resource, physics-integration, throughput and maintenance criteria can correlate; review double counting when measured ranges become available.

The executable assessment reports controls and perception bounds separately, then mixes the profiles with an explicit perception fraction. Sensitivity evaluates 0, 0.25, 0.5, 0.75 and 1; it also doubles/halves individual criterion weights and renormalizes in native verification cases. With the current completely unmeasured score ranges, all benefit intervals remain [0, 4] under any valid nonnegative normalized weighting. **No numerical ranking is justified.** Hard-gate evidence is also missing for every implementation. A, C2 and E additionally need an owner direction change. B, C1 and D are compatible architectural hypotheses, not selected or qualified products.

Coding agents may reduce the cost of custom code, but that is a hypothesis to measure. Compare paired changes under equal task and time budgets: edit-to-verified-frame latency, clean/incremental builds, human interventions, observability, failure diagnosis and regressions. Include asset/material authoring, physics validation and maintenance effort. Text-based state may help agents while a mature engine may save more work on lighting and sensor scenes. Neither outcome is assigned a score before measurement.

Compiling selected generated C with [Emscripten](https://emscripten.org/docs/compiling/WebAssembly.html) is technically plausible. First inspect exported runtime dependencies, ABI, buffers, numerical behavior and InputChecks; compare the same generated source to native OpenSysML. The existing native calculation package is not a browser-ready service. Python/SciPy search, external tools, production firmware and OpenSysML semantics do not become portable merely because a numerical kernel compiles.

## Experiments that can decide the next step

The [proposed slice](../../../models/configurations/simulation-study.sysml) binds current IC-01 by identity, with one registered Hatchery patch, directional waves, an identified simplified vessel model, a closed Rust heading loop, one mounted camera and a buoy/kayak/low floating target. It records synchronized truth, actual observations, commands, telemetry and imagery. Environmental and vessel parameters still need explicit sources before execution.

The model sets a 120-second demonstration, 20-ms plant step, 10-Hz 640×360 camera and 64/128/256-component comparisons. Its numerical trial thresholds include 1% spectral-variance consistency and 0.1-mm CPU/GPU geometric discrepancy. These provisional integration checks are not physical-fidelity requirements. A one-camera demonstration cannot establish the installed four-sector pipeline's throughput. Detector transfer limits and full-campaign turnaround remain unresolved allocations.

```sysml-report BlueDogSimulationDocuments::TechnologyExperiments
```

Near-term work is source/license acquisition, field parity, current-model force integration, one renderer and correct labels. More detailed waves, six-DOF/distributed forces, advanced optics/weather, wakes, large asset libraries, extra backends and hardware-in-the-loop follow demonstrated need. Real maritime imagery and physical motion/actuator trials are required before transferring the synthetic results to vessel claims.

## Evidence and reproducibility

The model is authoritative for obligations, candidate status, weights, score bounds, interfaces and proposed experiment settings. This reference records the external investigation and rationale. The [review procedure](../../../projects/sailing/architecture/check_study.py) retains native CLI results, exact source fingerprints and runtime identity under generated analysis output. It does not label a successful calculation or a parsed verification plan as accepted simulation or physical evidence.
