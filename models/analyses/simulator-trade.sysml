package BlueDogAnalysisSimulatorTrade {
    private import ScalarValues::*;
    doc /* Architecture trade for controls and visual avoidance, retaining the
     * existing Rust-core/React/C++-rendering direction. Scores are evidence
     * intervals, not invented measurements. Current intervals are unbounded
     * within the declared ordinal scale; no engine wins this study. Weights are
     * provisional engineering priorities and are explicitly sensitivity inputs. */
    enum def Evidence { unknown; passed; failed; }
    part def Criterion {
        attribute position : Integer;
        attribute label : String;
        attribute controlsWeight : Real;
        attribute perceptionWeight : Real;
        attribute measure : String;
        attribute evidenceNeeded : String;
    }
    part controls : Criterion {
        attribute :>> position = 1;
        attribute :>> label = "Controls fidelity";
        attribute :>> controlsWeight = 20;
        attribute :>> perceptionWeight = 4;
        attribute :>> measure = "Configured force/actuator integration and numerical/physical validation scope";
        attribute :>> evidenceNeeded = "controlLoop and identified plant coefficients";
    }
    part visual : Criterion {
        attribute :>> position = 2;
        attribute :>> label = "Visual avoidance fidelity";
        attribute :>> controlsWeight = 2;
        attribute :>> perceptionWeight = 20;
        attribute :>> measure = "Condition-specific detector/track discrepancy against held-out maritime imagery";
        attribute :>> evidenceNeeded = "sensorLoop including glint, wave occlusion, haze/night and low targets";
    }
    part integration : Criterion {
        attribute :>> position = 3;
        attribute :>> label = "Physics integration";
        attribute :>> controlsWeight = 12;
        attribute :>> perceptionWeight = 7;
        attribute :>> measure = "Reuse of native model/generated numerical kernels and production Rust firmware";
        attribute :>> evidenceNeeded = "native parity, configuration provenance and kernelPortability where proposed";
    }
    part determinism : Criterion {
        attribute :>> position = 4;
        attribute :>> label = "Determinism";
        attribute :>> controlsWeight = 12;
        attribute :>> perceptionWeight = 8;
        attribute :>> measure = "Replay/state/clock equivalence within the declared numeric and GPU domain";
        attribute :>> evidenceNeeded = "shuffled queries, checkpoint, event-order and reset comparisons";
    }
    part headless : Criterion {
        attribute :>> position = 5;
        attribute :>> label = "Headless execution";
        attribute :>> controlsWeight = 10;
        attribute :>> perceptionWeight = 5;
        attribute :>> measure = "Unattended isolated runs without interactive/editor dependencies";
        attribute :>> evidenceNeeded = "offline clean-start CI/campaign run and failure recovery";
    }
    part acceleration : Criterion {
        attribute :>> position = 6;
        attribute :>> label = "Accelerated execution";
        attribute :>> controlsWeight = 10;
        attribute :>> perceptionWeight = 5;
        attribute :>> measure = "Simulated mission hours per wall hour at identified fidelity/hardware";
        attribute :>> evidenceNeeded = "full history throughput with deadlines and failed trials retained";
    }
    part sensors : Criterion {
        attribute :>> position = 7;
        attribute :>> label = "Sensor products";
        attribute :>> controlsWeight = 3;
        attribute :>> perceptionWeight = 13;
        attribute :>> measure = "Synchronized RGB/depth/IDs, exposure, pose, visibility and output transfer cost";
        attribute :>> evidenceNeeded = "independent label/projection checks and installed-camera throughput";
    }
    part geography : Criterion {
        attribute :>> position = 8;
        attribute :>> label = "Geographic environments";
        attribute :>> controlsWeight = 3;
        attribute :>> perceptionWeight = 8;
        attribute :>> measure = "Offline CRS/datum/shore/depth/asset pipeline and collision registration";
        attribute :>> evidenceNeeded = "registered Hatchery patch and licensed manifests/control points";
    }
    part agentIteration : Criterion {
        attribute :>> position = 9;
        attribute :>> label = "Coding-agent iteration";
        attribute :>> controlsWeight = 8;
        attribute :>> perceptionWeight = 7;
        attribute :>> measure = "Median edit-to-verified-result time and human interventions for paired tasks";
        attribute :>> evidenceNeeded = "backendComparison; equal task/time budget and cold/warm build timings";
    }
    part complexity : Criterion {
        attribute :>> position = 10;
        attribute :>> label = "Architectural complexity";
        attribute :>> controlsWeight = 5;
        attribute :>> perceptionWeight = 4;
        attribute :>> measure = "Maintained integrations, generated/editor state and failure boundaries";
        attribute :>> evidenceNeeded = "working vertical slice, dependency inventory and recovery diagnosis";
    }
    part extensibility : Criterion {
        attribute :>> position = 11;
        attribute :>> label = "Extensibility";
        attribute :>> controlsWeight = 4;
        attribute :>> perceptionWeight = 4;
        attribute :>> measure = "Measured effort to add a specialized sensor/water material without duplicating physics";
        attribute :>> evidenceNeeded = "paired sensor/shader change and semantic parity check";
    }
    part deployment : Criterion {
        attribute :>> position = 12;
        attribute :>> label = "Deployment";
        attribute :>> controlsWeight = 3;
        attribute :>> perceptionWeight = 4;
        attribute :>> measure = "Reproducible desktop/offline/cloud packaging with explicit runtime/browser needs";
        attribute :>> evidenceNeeded = "clean-machine installation and offline dataset run";
    }
    part performance : Criterion {
        attribute :>> position = 13;
        attribute :>> label = "Computational performance";
        attribute :>> controlsWeight = 3;
        attribute :>> perceptionWeight = 5;
        attribute :>> measure = "CPU/GPU time, memory, frame latency and bytes per labeled frame";
        attribute :>> evidenceNeeded = "profile identical snapshots and quality budget on named hardware";
    }
    part maintenance : Criterion {
        attribute :>> position = 14;
        attribute :>> label = "Maintainability";
        attribute :>> controlsWeight = 3;
        attribute :>> perceptionWeight = 3;
        attribute :>> measure = "Reproducible build/upgrade and asset migration effort with regression evidence";
        attribute :>> evidenceNeeded = "dependency/toolchain inventory and one upgrade/rebuild trial";
    }
    part licensing : Criterion {
        attribute :>> position = 15;
        attribute :>> label = "Licensing and cost";
        attribute :>> controlsWeight = 2;
        attribute :>> perceptionWeight = 3;
        attribute :>> measure = "Verified code/asset/data/runtime rights and intended deployment cost";
        attribute :>> evidenceNeeded = "dated license manifest, chosen versions/use and distribution review";
    }
    ref part criteria : Criterion [15] ordered = (controls,visual,integration,determinism,headless,acceleration,sensors,geography,agentIteration,complexity,extensibility,deployment,performance,maintenance,licensing);
    part def Candidate {
        attribute label : String;
        attribute architecture : String;
        attribute ownerDirectionCompatible : Boolean;
        attribute directionReason : String;
        attribute supportingEvidence : String;
        attribute uncertainty : String;
        attribute gates : Evidence [6] ordered nonunique default = (Evidence::unknown,Evidence::unknown,Evidence::unknown,Evidence::unknown,Evidence::unknown,Evidence::unknown);
        attribute lower : Real [15] ordered nonunique default = (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0);
        attribute upper : Real [15] ordered nonunique default = (4,4,4,4,4,4,4,4,4,4,4,4,4,4,4);
        doc /* Gate order: model/generated-kernel authority; production firmware
         * and truth isolation; clock/replay/reset contract; intended-use plant
         * and sensor credibility; unattended/offline execution; code/asset/data
         * rights. Passed means evidence for the declared study scope, not vessel
         * qualification. Owner implementation direction is a separate veto.
         * Score anchors: 0 demonstrated unusable; 1 substantial unmet scope;
         * 2 slice demonstrated with material extension work; 3 intended campaign
         * demonstrated; 4 campaign plus measured deployment/maintenance margin.
         * Unknown is [0,4], not a neutral score. Benefits never compensate gates. */
    }
    part browser : Candidate {
        attribute :>> label = "A - Three.js application";
        attribute :>> architecture = "JS/TS scene and application; Three.js/WebGL2, custom GLSL; proposed native/WASM numerical and Rust firmware bridge; WebGPU/TSL a separate future port";
        attribute :>> ownerDirectionCompatible = false;
        attribute :>> directionReason = "A complete JS-owned simulator or JS sensor-rendering backend changes the retained Rust-core/C++ renderer direction; requires owner disposition. A review-only Three.js viewer is a different scope.";
        attribute :>> supportingEvidence = "Live Hatchery/Hawaii applications and delivered JS module inventory; Three.js render targets and async readback documented. Bundle physics/JONSWAP unverified.";
        attribute :>> uncertainty = "Small-target optical transfer, label passes, offline browser/GPU behavior, data readback and native/WASM kernel/firmware integration are unmeasured.";
    }
    part unreal : Candidate {
        attribute :>> label = "B - Rust core with Unreal C++ renderer";
        attribute :>> architecture = "Independent Rust world/firmware with a C++ Unreal sensor adapter, identified terrain/assets and command-line/offscreen capture; engine physics is not authoritative";
        attribute :>> ownerDirectionCompatible = true;
        attribute :>> directionReason = "Compatible only with engine used for rendering and snapshot-driven scene presentation; Rust retains dynamics, time and campaign behavior.";
        attribute :>> supportingEvidence = "Epic documents MRQ command-line/Python execution and render passes; these do not establish real-time firmware-loop capture or packaged label availability.";
        attribute :>> uncertainty = "Rust/C ABI integration, warmup/temporal history, runtime object/depth/occlusion outputs, unattended GPU deployment, licensing and project build cost need a slice.";
    }
    part vulkan : Candidate {
        attribute :>> label = "C1 - Rust core with custom C++ Vulkan renderer";
        attribute :>> architecture = "Rust world/firmware; C++ renderer with Vulkan/SPIR-V, explicit resources/fences; choose windowing, glTF loading, terrain/material pipeline and offscreen image exports";
        attribute :>> ownerDirectionCompatible = true;
        attribute :>> directionReason = "Retains Rust simulation and C++ rendering; raw graphics control does not supply a complete asset or sensor pipeline.";
        attribute :>> supportingEvidence = "Khronos specifies SPIR-V and validation tooling. Existing generated C is native, but no Blue Dog renderer or performance benchmark exists.";
        attribute :>> uncertainty = "Asset tooling, PBR/sky/water/atmosphere, labels, synchronization, driver portability and long-term maintenance may exceed the saved integration cost.";
    }
    part wgpu : Candidate {
        attribute :>> label = "C2 - Rust core and Rust/wgpu renderer";
        attribute :>> architecture = "Rust world and custom renderer using wgpu/WebGPU abstraction over Vulkan or other backends; not raw Vulkan and not C++ rendering";
        attribute :>> ownerDirectionCompatible = false;
        attribute :>> directionReason = "Rust-rendering variant requires revisiting the retained C++ renderer direction. The abstraction reduces API burden but does not supply a marine scene/asset engine.";
        attribute :>> supportingEvidence = "wgpu documents native Vulkan/Metal/D3D12/OpenGL and browser backends; no Blue Dog implementation evidence.";
        attribute :>> uncertainty = "Feature/format/backend parity, custom asset/material work and GPU memory/output behavior remain unmeasured.";
    }
    part hybrid : Candidate {
        attribute :>> label = "D - One Rust core, staged renderer adapters";
        attribute :>> architecture = "Rust headless controls core plus one C++ sensor renderer initially; optional Three.js review viewer and later qualified rendering adapter; same world/field/clock/firmware";
        attribute :>> ownerDirectionCompatible = true;
        attribute :>> directionReason = "Preserves modeled language ownership. Recommends a boundary and staged experiments, not simultaneous implementation or a selected renderer.";
        attribute :>> supportingEvidence = "Existing BlueDogSimulationArchitecture and typed snapshot/clock/C-ABI contracts support this decomposition; semantic declarations are not implementation evidence.";
        attribute :>> uncertainty = "Adapter/schema/asset and cross-renderer consistency costs need measurement; one core avoids duplicate equations but not optical calibration or integration work.";
    }
    part unityContext : Candidate {
        attribute :>> label = "E - Unity context comparison";
        attribute :>> architecture = "External Rust core with Unity rendering/asset/sensor adapter; retained as contextual comparison, not an existing Blue Dog repository implementation";
        attribute :>> ownerDirectionCompatible = false;
        attribute :>> directionReason = "Unity-managed scene/render adapter does not meet the retained C++ renderer direction without a new owner disposition.";
        attribute :>> supportingEvidence = "Earlier engine discussion only; no Unity baseline or selected dependency found in the inspected repository model.";
        attribute :>> uncertainty = "No version-specific prototype or license assessment was performed; do not transfer work-project engine conclusions to Blue Dog.";
    }
    analysis def Assessment {
        subject candidate : Candidate;
        in attribute perceptionFraction : Real default = 0.5;
        in attribute perturbedCriterion : Integer default = 0;
        in attribute weightMultiplier : Real default = 1;
        attribute positionsValid : Boolean = criteria->ControlFunctions::forAll { in criterion : Criterion;
            criterion.position >= 1 and criterion.position <= 15 and
            criteria->ControlFunctions::select { in other : Criterion; other.position == criterion.position }->SequenceFunctions::size() == 1 };
        attribute controlsTotal : Real = NumericalFunctions::sum(criteria->ControlFunctions::collect { in c : Criterion; c.controlsWeight*(if c.position == perturbedCriterion ? weightMultiplier else 1) });
        attribute perceptionTotal : Real = NumericalFunctions::sum(criteria->ControlFunctions::collect { in c : Criterion; c.perceptionWeight*(if c.position == perturbedCriterion ? weightMultiplier else 1) });
        out attribute inputsValid : Boolean = perceptionFraction >= 0 and perceptionFraction <= 1 and positionsValid and perturbedCriterion >= 0 and perturbedCriterion <= 15 and weightMultiplier > 0 and controlsTotal > 0 and perceptionTotal > 0 and
            NumericalFunctions::sum(criteria.controlsWeight) == 100 and NumericalFunctions::sum(criteria.perceptionWeight) == 100 and
            criteria->ControlFunctions::forAll { in c : Criterion; c.controlsWeight >= 0 and c.perceptionWeight >= 0 } and
            (1..15)->ControlFunctions::forAll { in i : Integer; candidate.lower#(i) >= 0 and candidate.upper#(i) <= 4 and candidate.lower#(i) <= candidate.upper#(i) };
        out attribute controlsLower : Real = NumericalFunctions::sum(criteria->ControlFunctions::collect { in c : Criterion; c.controlsWeight*(if c.position == perturbedCriterion ? weightMultiplier else 1)*candidate.lower#(c.position) })/controlsTotal;
        out attribute controlsUpper : Real = NumericalFunctions::sum(criteria->ControlFunctions::collect { in c : Criterion; c.controlsWeight*(if c.position == perturbedCriterion ? weightMultiplier else 1)*candidate.upper#(c.position) })/controlsTotal;
        out attribute perceptionLower : Real = NumericalFunctions::sum(criteria->ControlFunctions::collect { in c : Criterion; c.perceptionWeight*(if c.position == perturbedCriterion ? weightMultiplier else 1)*candidate.lower#(c.position) })/perceptionTotal;
        out attribute perceptionUpper : Real = NumericalFunctions::sum(criteria->ControlFunctions::collect { in c : Criterion; c.perceptionWeight*(if c.position == perturbedCriterion ? weightMultiplier else 1)*candidate.upper#(c.position) })/perceptionTotal;
        out attribute combinedLower : Real = (1-perceptionFraction)*controlsLower+perceptionFraction*perceptionLower;
        out attribute combinedUpper : Real = (1-perceptionFraction)*controlsUpper+perceptionFraction*perceptionUpper;
        out attribute knownGateFailure : Boolean = candidate.gates->ControlFunctions::exists { in g : Evidence; g == Evidence::failed };
        out attribute gatesDemonstrated : Boolean = candidate.gates->ControlFunctions::forAll { in g : Evidence; g == Evidence::passed };
        out attribute eligibleForSelection : Boolean = inputsValid and candidate.ownerDirectionCompatible and gatesDemonstrated;
        return disposition : String = if not inputsValid ? "Invalid trade inputs" else if not candidate.ownerDirectionCompatible ? "Owner direction change required" else if knownGateFailure ? "Resolve failed hard constraint" else if not gatesDemonstrated ? "Inconclusive: hard-constraint evidence missing" else "Eligible for evidence-based comparison; no automatic selection";
        objective validStudy { require constraint { inputsValid } }
    }
    analysis browserAssessment : Assessment { subject :>> candidate = browser; }
    analysis unrealAssessment : Assessment { subject :>> candidate = unreal; }
    analysis vulkanAssessment : Assessment { subject :>> candidate = vulkan; }
    analysis wgpuAssessment : Assessment { subject :>> candidate = wgpu; }
    analysis hybridAssessment : Assessment { subject :>> candidate = hybrid; }
    analysis unityAssessment : Assessment { subject :>> candidate = unityContext; }
    item recommendation : EngineeringDecisions::DecisionRecord {
        attribute :>> recordState = EngineeringDecisions::RecordState::openQuestion;
        attribute :>> question = "Which C++ sensor renderer can meet the controls/perception contract with acceptable measured effort?";
        attribute :>> disposition = "Recommend retaining the single Rust simulation core and staging one rendering adapter. No engine downselect; Three.js is a useful review/prototype hypothesis, not a demonstrated sensor-validation backend.";
        attribute :>> evidenceNeeded = "waveParity, controlLoop, sensorLoop and backendComparison; source/license acquisition remains incomplete";
        attribute :>> owner = "David Ingraham";
        attribute :>> accepted = false;
    }
    dependency controlsBasis from controls to BlueDogSimulationRequirements::closedLoopPlant;
    dependency visualBasis from visual to BlueDogSimulationRequirements::renderedPerception;
    dependency integrationBasis from integration to BlueDogSimulationRequirements::numericalPortability;
    dependency replayBasis from determinism to BlueDogSimulationRequirements::executionTime;
    dependency unattendedBasis from headless to BlueDogSimulationRequirements::campaignExecution;
    dependency accelerationBasis from acceleration to BlueDogSimulationRequirements::campaignExecution;
    dependency labelBasis from sensors to BlueDogSimulationRequirements::sensorTruthProducts;
    dependency geographyBasis from geography to BlueDogSimulationRequirements::geographicPedigree;
    dependency workflowBasis from agentIteration to BlueDogSimulationRequirements::programmaticWorkflow;
    dependency boundaryBasis from complexity to BlueDogSimulationRequirements::backendInterchange;
    dependency extensionBasis from extensibility to BlueDogSimulationRequirements::fidelityModes;
    dependency deploymentBasis from deployment to BlueDogSimulationRequirements::campaignExecution;
    dependency performanceBasis from performance to BlueDogSimulationRequirements::renderedPerception;
    dependency maintenanceBasis from maintenance to BlueDogSimulationRequirements::firmwareComparison;
    dependency licenseBasis from licensing to BlueDogSimulationRequirements::geographicPedigree;
    dependency baseline from hybrid to BlueDogSimulationArchitecture::simulator;
    dependency nextEvidence from recommendation to BlueDogConfigurationSimulationStudy::backendComparison;
}
