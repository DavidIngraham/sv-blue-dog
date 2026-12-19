package BlueDogLoopVerification {
    private import ScalarValues::*;
    doc /* Scoped implementation of existing SIM obligations for code development.
     * Firmware algorithms live in projects/sailing/src. Native operating policy
     * remains authoritative. These interfaces refine payloads for this experiment. */
    item def ContactScan :> BlueDogFirmwareArchitecture::PlatformObservation {
        attribute rangeM : Real [0..2] ordered nonunique;
        attribute bearingRad : Real [0..2] ordered nonunique;
        attribute relativeEastMps : Real [0..2] ordered nonunique;
        attribute relativeNorthMps : Real [0..2] ordered nonunique;
        doc /* V1. Relative ENU velocities estimated by the observation service.
         * Bearing from east towards north. Equal ordered lengths. Valid empty scan
         * differs from missed delivery. No actor identity or true dimensions. */
    }
    item def Snapshot {
        item truth : BlueDogSimulationInterfaces::WorldTruth;
        item environment : BlueDogSimulationEnvironment::Definition;
        doc /* Replay v1. FRD axes expressed in ENU, pose at CG, elapsed ns.
         * React review consumes immutable Rust frames at capture time. C++ scene
         * rendering and detector qualification stay separate under SIM-008/027. */
    }
    part experiment {
        ref part profile = BlueDogPlanningConfiguration::nr01;
        part control : BlueDogFirmwareArchitecture::VesselControlRust;
        part field : BlueDogSimulationEnvironment::SharedFieldRust;
        attribute code : String = "projects/sailing/src, tools/boat_analysis/sailing_loop.py";
        attribute evidence : String = "projects/sailing/analysis/README.md";
        attribute scope : String = "Sailing and team abort on synthetic reach. U575ZI link fixture only. No assigned pins, RTOS, independent motor, rendered sensing or mission qualification.";
    }
    requirement def LoopContract {
        doc /* In the NR-01 experiment, firmware shall receive only time-valid operational data, inhibit expired outputs and retain abort through restart. Replay shall reproduce sampled water elevation within the configured demonstration tolerance. */
    }
    requirement loopContract : LoopContract;
    verification def LoopCheck {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Run cargo tests and projects/sailing/tests/test_sailing_loop.py.
         * Compare matched seeds and half/quarter steps, compare sampled surface at
         * recorded positions, inject loss plus prior abort and newer/older packets.
         * Inspect swept contacts, achieved coverage, retrieval requests and gaps
         * through the observation horizon. Target timing and field evidence open. */
        objective acceptance { verify loopContract; }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    item def BrowserRun {
        item windSea : BlueDogSimulationEnvironment::WaveSystem;
        item swell : BlueDogSimulationEnvironment::WaveSystem [0..1];
        item observedFrame : Snapshot;
        attribute stepMs : Integer;
        attribute seed : Integer;
        attribute policy : String;
        doc /* Same v1 job in native and WebAssembly river. Rust owns all time
         * and state, including observations. React and WebGL consume snapshots.
         * Live grants advance consecutive integration boundaries. Replaying or
         * orbiting paused views shall leave control and transport state intact.
         * Synthetic banks have no surveyed terrain or optical calibration. */
    }
    requirement def PortableTrial {
        doc /* The browser shall execute the NR-01 closed loop locally from
         * pinned configuration values and export a repeatable job. Native batches
         * shall run without a graphics or browser dependency. Both shall use the
         * same Rust JONSWAP generator, sensor transport and vessel controller. */
    }
    requirement portableTrial : PortableTrial;
    verification def BrowserCheck {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Run projects/sailing/tests/test_sailing_loop.py and
         * projects/sailing/replay/check.mjs. Check phase and spectral moments,
         * crest and stationary calm, paired short crossing and fault jobs,
         * identical grants, terminal and retrieval decisions, position error
         * below 0.01 m on test cases and sampled mesh elevation error within
         * Inputs.parity. Measure headless throughput separately. No claim for
         * arbitrary chaotic paths, installed sensors or generated C portability.
         * See projects/sailing/README.md and projects/sailing/analysis/browser.md. */
        objective acceptance { verify portableTrial; }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    requirement def RigComparison {
        doc /* The NR-01 trial shall separate inherited, explored and held-out
         * results. It shall report solver termination and unchanged starts, and
         * evaluate wing moments, steering demand, sampling, mission outcomes
         * and safety under paired disturbances before recommending a layout. */
    }
    requirement rigComparison : RigComparison;
    verification def RigCheck {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Run tools.boat_analysis.cli sail optimize in allocation-study
         * mode. Check equal case lists, mass translation and pressure signs,
         * reject safety regressions, replay the frozen finalist with finer
         * steps and untouched weather/fault seeds. Retain unsuccessful rows.
         * See tools/boat_analysis/optimization/rig.py, projects/sailing/src/river/plant.rs,
         * tests/tooling/analysis/test_design_frontier.py,
         * projects/sailing/tests/test_sailing_loop.py and projects/sailing/analysis/rig.md.
         * No inferred hardware fit, global optimum or mission qualification. */
        objective acceptance { verify rigComparison; }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency rigTrial from rigComparison to BlueDogSailingLoop::RigTrial;
    dependency rigLoop from rigComparison to portableTrial;
    dependency rigDynamics from rigComparison to BlueDogSimulationRequirements::dynamicsAdmission;
    dependency browserInputs from BrowserRun to BlueDogSailingLoop::Spectrum;
    dependency physicalWater from BrowserRun to BlueDogSimulationRequirements::waveRealization;
    dependency reviewLayer from BrowserRun to BlueDogSimulationRequirements::backendInterchange;
    dependency trialExecution from portableTrial to BlueDogSimulationRequirements::programmaticWorkflow;
    dependency sameLoop from portableTrial to experiment;
    dependency configuration from experiment to BlueDogSailingLoop::Inputs;
    dependency deployment from experiment to BlueDogControlDeployment::gorge;
    dependency originalTrial from experiment to BlueDogConfigurationSimulationStudy::controlLoop;
    dependency firmware from experiment to BlueDogSimulationRequirements::productionFirmware;
    dependency isolation from ContactScan to BlueDogSimulationRequirements::interfaceIsolation;
    dependency field from Snapshot to BlueDogSimulationRequirements::sharedEnvironment;
    dependency motion from experiment to BlueDogSimulationRequirements::closedLoopPlant;
    dependency output from experiment to BlueDogBehavior::Contracts::SailingActuationGate;
    dependency safety from experiment to BlueDogBehavior::MissionLogic::SupervisoryCycle;
    dependency timely from experiment to BlueDogRequirementsSafety::avoidanceCommandDeadline;
    dependency freshness from experiment to BlueDogRequirementsOperation::staleNavigationInvalidation;
    dependency tactics from experiment to BlueDogPlanningBehavior::ArbitrateManeuver;
    dependency alternatives from experiment to BlueDogPlanningDecisions::stochasticGraph;
    dependency baseline from experiment to BlueDogPlanningDecisions::scheduledControl;
    requirement def SectionComparison {
        doc /* The wing experiment shall preserve the physical leading edge,
         * both tack signs, pivot and modeled stops. It shall distinguish
         * CAD shape, attached-flow table, off-domain assumptions and
         * unverified mechanical fit in replay and numerical comparisons. */
    }
    requirement sectionComparison : SectionComparison;
    verification def SectionCheck {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Check forward and reverse table signs, moment transfer, support
         * limits, matched cases and browser section geometry. Run sail airfoil
         * through tools/boat_analysis/optimization/section.py. See
         * projects/sailing/src/river/section.rs, projects/sailing/tests/test_sailing_loop.py
         * and projects/sailing/analysis/section.md. A passing software check alone
         * cannot establish aerodynamic performance or a physical installation. */
        objective acceptance { verify sectionComparison; }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency sectionInputs from sectionComparison to BlueDogSailingLoop::SectionTrial;
    dependency sectionControl from sectionComparison to rigComparison;
}
