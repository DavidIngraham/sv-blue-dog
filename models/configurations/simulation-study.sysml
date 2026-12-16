package BlueDogConfigurationSimulationStudy {
    private import ScalarValues::*;
    doc /* Proposed numerical experiment, not an operating envelope or accepted
     * simulator fidelity allocation. Resolve current IC-01 inputs natively and
     * retain all source hashes; no archived solved sailing state is substituted.
     * Start with one renderer. The complete installed camera bank remains a
     * separate throughput and scene-coverage qualification objective. */
    part def Slice {
        ref part vessel : MarineDesign::Design;
        attribute scenarioName : String;
        attribute durationS : Real;
        attribute plantStepS : Real;
        attribute imageRateHz : Real;
        attribute imageWidthPx : Integer;
        attribute imageHeightPx : Integer;
        attribute componentCounts : Integer [1..*] ordered nonunique;
        attribute seed : Integer;
        attribute varianceRelativeTolerance : Real;
        attribute cpuGpuElevationToleranceM : Real;
        attribute headingStepConvergenceDeg : Real;
        attribute controllerSettledErrorDeg : Real;
        attribute observationClockToleranceNs : Integer;
        attribute minimumRealtimeRatio : Real;
        attribute approvedForPhysicalClaims : Boolean default false;
    }
    part hatcherySlice : Slice {
        ref part :>> vessel = BlueDogConfigurationIC01::design;
        attribute :>> scenarioName = "Hatchery offline patch, calm + wind sea + crossing swell";
        attribute :>> durationS = 120;
        attribute :>> plantStepS = 0.02;
        attribute :>> imageRateHz = 10;
        attribute :>> imageWidthPx = 640;
        attribute :>> imageHeightPx = 360;
        attribute :>> componentCounts = (64,128,256);
        attribute :>> seed = 6521;
        attribute :>> varianceRelativeTolerance = 0.01;
        attribute :>> cpuGpuElevationToleranceM = 0.0001;
        attribute :>> headingStepConvergenceDeg = 0.5;
        attribute :>> controllerSettledErrorDeg = 5;
        attribute :>> observationClockToleranceNs = 0;
        attribute :>> minimumRealtimeRatio = 1;
        doc /* Engineering trial thresholds, provisionally chosen to expose
         * integration errors with a small dataset. Declare camera calibration,
         * geometry, plant coefficients, wind/current, Hs/Tp/direction/depth and
         * hardware before running; these are intentionally not fabricated here.
         * Calm heading convergence precedes disturbance tests. The 5-degree
         * settled-heading target is a demonstration target, not a vessel
         * control requirement. No inference of field performance from success. */
    }
    item def Experiment {
        attribute question : String;
        attribute configuration : String;
        attribute procedure : String;
        attribute successCriterion : String;
        attribute remainingUncertainty : String;
    }
    item waveParity : Experiment {
        attribute :>> question = "Can arbitrary CPU queries and rendered wave geometry share a deterministic physical field?";
        attribute :>> configuration = "hatcherySlice; declared calm, single-wave, wind-sea and crossing-swell realizations";
        attribute :>> procedure = "Normalize spectral quadrature to Hs variance; compare 64/128/256 components and native deep/finite-depth limits; compare CPU/GPU at identical positions and capture times; replay checkpoint and shuffled queries.";
        attribute :>> successCriterion = "Declared variance and elevation tolerances met; gradients/velocity/acceleration checked against independent single-wave references; no phase reset, hidden clock advancement or GPU-dependent plant call.";
        attribute :>> remainingUncertainty = "Real Gorge spectrum, depth/current gradients, breaking, wakes and water optical appearance are not qualified.";
    }
    item controlLoop : Experiment {
        attribute :>> question = "Can the production Rust controller close a useful loop around current model-derived sailing physics?";
        attribute :>> configuration = "hatcherySlice; identified Rust firmware build and current IC-01 properties";
        attribute :>> procedure = "Steady VPP consistency, then surge/sway/yaw and roll if identified; calm heading step before waves/current/gusts; halve plant step twice; inject delayed/missing observations, saturation, reset and reordered faults.";
        attribute :>> successCriterion = "Achieved calm heading and step convergence satisfy the slice targets with preserved state, event order and truth isolation; missing coefficients cause explicit unsupported outcomes.";
        attribute :>> remainingUncertainty = "Added mass, inertia, damping, wave excitation and actuator identification remain necessary before dynamic-performance claims.";
    }
    item sensorLoop : Experiment {
        attribute :>> question = "Does a candidate renderer produce synchronized, useful maritime sensor evidence?";
        attribute :>> configuration = "hatcherySlice; calibrated one-camera demonstration with buoy, kayak and low floating object";
        attribute :>> procedure = "Render RGB/depth/IDs and independently check projection, clipping and water occlusion; vary glare, haze, night and attitude; run actual detector/tracker and closed-loop response; freeze paired real/held-out imagery cohorts.";
        attribute :>> successCriterion = "Exact frame/time/entity association, no labels reaching firmware, zero unexplained dropped frames and measured 10-Hz slice throughput; report detector/track discrepancy by condition without inventing a sim-to-real acceptance limit.";
        attribute :>> remainingUncertainty = "Real-image transfer and complete installed camera throughput remain unqualified even if the small slice runs in real time.";
    }
    item backendComparison : Experiment {
        attribute :>> question = "Which renderer is adequate at the lowest measured development and operating cost?";
        attribute :>> configuration = "Paired snapshots/seeds and identical camera/asset budgets; first one C++ backend, then only a justified challenger";
        attribute :>> procedure = "Measure cold/warm builds, edit-to-verified-frame time, human interventions, crashes, GPU/CPU/memory, image transfer and dataset throughput. Repeat a defined shading/label/change task with coding agents under equal time budgets.";
        attribute :>> successCriterion = "Report repeatable timings, implementation gaps and uncertainty; update criterion score ranges only with linked evidence and rerun controls/perception weight sensitivity.";
        attribute :>> remainingUncertainty = "A coding-agent productivity advantage is a hypothesis; framework integration and dataset quality costs may dominate.";
    }
    item kernelPortability : Experiment {
        attribute :>> question = "Can selected generated numerical kernels run natively and in WebAssembly without changing authority?";
        attribute :>> configuration = "Identical generated C, declared native compiler and Emscripten version; numerical checks only";
        attribute :>> procedure = "Compile an existing small pure calculation and its InputChecks; compare named outputs and missing/boundary/interleaved calls to native OpenSysML; inspect ABI, memory growth and math differences.";
        attribute :>> successCriterion = "Native criteria judge parity within declared numerical tolerances; input failures remain failures. No second parser and no claim that OpenSysML services, Python/SciPy or the complete firmware are thereby browser portable.";
        attribute :>> remainingUncertainty = "No WebAssembly toolchain is introduced or portability credited by this study.";
    }
    dependency owner from hatcherySlice to BlueDogSimulationArchitecture::simulator;
    dependency mission from controlLoop to BlueDogRequirements::roundTrip;
    dependency perception from sensorLoop to BlueDogSimulationRequirements::renderedPerception;
    dependency sharedField from waveParity to BlueDogSimulationRequirements::sharedEnvironment;
    dependency design from kernelPortability to BlueDogSimulationRequirements::numericalPortability;
}
