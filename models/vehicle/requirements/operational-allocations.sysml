package BlueDogOperationalAllocations {
    private import BlueDogRequirementsBasis::*;
    private import BlueDogRequirements::*;
    private import RequirementDerivation::*;
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import GorgeChallenge::*;
    private import BlueDogGoals::*;
    private import ModelingMetadata::refinement;
    metadata decisionLiftMass : AllocationDecision about BlueDogRequirementsHandling::LiftMass {
        source = "Retained baseline P-102; BlueDogRequirementsBasis::basis16 records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "P-102 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in P-102 LiftMass; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for P-102; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::TransportabilityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of P-102: Measure timed handling tasks, carried loads and setup interfaces with one adult and permitted aids; compare the selected limit with repeatability, fatigue and launch/retrieval conditions. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionSetupDuration : AllocationDecision about BlueDogRequirementsHandling::SetupDuration {
        source = "Retained baseline P-103; BlueDogRequirementsBasis::basis17 records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "P-103 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in P-103 SetupDuration; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for P-103; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::TransportabilityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of P-103: Measure timed handling tasks, carried loads and setup interfaces with one adult and permitted aids; compare the selected limit with repeatability, fatigue and launch/retrieval conditions. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionPackDuration : AllocationDecision about BlueDogRequirementsHandling::PackDuration {
        source = "Retained baseline P-104; BlueDogRequirementsBasis::basis18 records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "P-104 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in P-104 PackDuration; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for P-104; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::TransportabilityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of P-104: Measure timed handling tasks, carried loads and setup interfaces with one adult and permitted aids; compare the selected limit with repeatability, fatigue and launch/retrieval conditions. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionWindSampleCadence : AllocationDecision about BlueDogRequirementsWind::WindSampleCadence {
        source = "Retained baseline E-146; BlueDogRequirementsBasis::basis19 records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-146 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-146 WindSampleCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-146; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::WindObservationVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-146: Correlate the installed wind observation with a traceable reference across the declared flow/heel/trim matrix; reconcile local apparent-wind errors and the 10 m true-wind admission estimate before accepting the limit. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionWindSpeedAccuracy : AllocationDecision about BlueDogRequirementsWind::WindSpeedAccuracy {
        source = "Retained baseline E-147; BlueDogRequirementsBasis::basis20 records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-147 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-147 WindSpeedAccuracy; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-147; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::WindObservationVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-147: Correlate the installed wind observation with a traceable reference across the declared flow/heel/trim matrix; reconcile local apparent-wind errors and the 10 m true-wind admission estimate before accepting the limit. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionWindDirectionAccuracy : AllocationDecision about BlueDogRequirementsWind::WindDirectionAccuracy {
        source = "Retained baseline E-148; BlueDogRequirementsBasis::basis21 records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-148 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-148 WindDirectionAccuracy; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-148; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::WindObservationVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-148: Correlate the installed wind observation with a traceable reference across the declared flow/heel/trim matrix; reconcile local apparent-wind errors and the 10 m true-wind admission estimate before accepting the limit. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionPositionAccuracy : AllocationDecision about BlueDogRequirementsOperation::PositionAccuracy {
        source = "Retained baseline E-108; BlueDogRequirementsBasis::basis22 records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-108 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-108 PositionAccuracy; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-108; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationAndControlVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-108: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionHeadingAccuracy : AllocationDecision about BlueDogRequirementsOperation::HeadingAccuracy {
        source = "Retained baseline E-109; BlueDogRequirementsBasis::basis23 records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-109 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-109 HeadingAccuracy; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-109; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationAndControlVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-109: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionRightingDeadline : AllocationDecision about BlueDogRequirementsSurvival::RightingDeadline {
        source = "Retained baseline N-118; BlueDogRequirementsBasis::basis24 records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "N-118 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in N-118 RightingDeadline; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for N-118; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::SelfRightingVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of N-118: Establish representative site/casualty exposure and configuration-specific functional recovery; compare the selected boundary or response limit with measured failure margins and interacting exposures. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionEnergyEstimateCadence : AllocationDecision about BlueDogRequirementsOperation::EnergyEstimateCadence {
        source = "Retained baseline E-101; BlueDogRequirementsBasis::basisEnergyEstimateCadence records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-101 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-101 EnergyEstimateCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-101; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::EnergyAwarenessVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-101: Correlate installed energy estimates and reserve timing with calibrated withdrawal and temperature/aging evidence; compare the selected bound with route-dependent recovery margin. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionReserveEstimateCadence : AllocationDecision about BlueDogRequirementsOperation::ReserveEstimateCadence {
        source = "Retained baseline E-102; BlueDogRequirementsBasis::basisReserveEstimateCadence records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-102 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-102 ReserveEstimateCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-102; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::EnergyAwarenessVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-102: Correlate installed energy estimates and reserve timing with calibrated withdrawal and temperature/aging evidence; compare the selected bound with route-dependent recovery margin. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionEnergyEstimateAccuracy : AllocationDecision about BlueDogRequirementsOperation::EnergyEstimateAccuracy {
        source = "Retained baseline E-103; BlueDogRequirementsBasis::basisEnergyEstimateAccuracy records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-103 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-103 EnergyEstimateAccuracy; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-103; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::EnergyAwarenessVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-103: Correlate installed energy estimates and reserve timing with calibrated withdrawal and temperature/aging evidence; compare the selected bound with route-dependent recovery margin. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionGuidanceUpdateCadence : AllocationDecision about BlueDogRequirementsOperation::GuidanceUpdateCadence {
        source = "Retained baseline E-105; BlueDogRequirementsBasis::basisGuidanceUpdateCadence records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-105 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-105 GuidanceUpdateCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-105; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationAndControlVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-105: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionSailCommandCadence : AllocationDecision about BlueDogRequirementsOperation::SailCommandCadence {
        source = "Retained baseline E-106; BlueDogRequirementsBasis::basisSailCommandCadence records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-106 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-106 SailCommandCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-106; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationAndControlVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-106: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionSteeringCommandCadence : AllocationDecision about BlueDogRequirementsOperation::SteeringCommandCadence {
        source = "Retained baseline E-107; BlueDogRequirementsBasis::basisSteeringCommandCadence records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-107 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-107 SteeringCommandCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-107; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationAndControlVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-107: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionRestartDeadline : AllocationDecision about BlueDogRequirementsOperation::RestartDeadline {
        source = "Retained baseline E-110; BlueDogRequirementsBasis::basisRestartDeadline records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-110 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-110 RestartDeadline; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-110; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::ResetRecoveryVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-110: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionLowEnergyEntry : AllocationDecision about BlueDogRequirementsOperation::LowEnergyEntry {
        source = "Retained baseline E-114; BlueDogRequirementsBasis::basisLowEnergyEntry records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-114 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-114 LowEnergyEntry; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-114; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::LowEnergyRecoveryVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-114: Correlate installed energy estimates and reserve timing with calibrated withdrawal and temperature/aging evidence; compare the selected bound with route-dependent recovery margin. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionLowEnergyExit : AllocationDecision about BlueDogRequirementsOperation::LowEnergyExit {
        source = "Retained baseline E-118; BlueDogRequirementsBasis::basisLowEnergyExit records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-118 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-118 LowEnergyExit; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-118; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::LowEnergyRecoveryVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-118: Correlate installed energy estimates and reserve timing with calibrated withdrawal and temperature/aging evidence; compare the selected bound with route-dependent recovery margin. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionTelemetryDeliveryCadence : AllocationDecision about BlueDogRequirementsOperation::TelemetryDeliveryCadence {
        source = "Retained baseline E-120; BlueDogRequirementsBasis::basisTelemetryDeliveryCadence records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-120 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-120 TelemetryDeliveryCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-120; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::LowEnergyRecoveryVerification; BlueDogVerificationRequirements::CommunicationsVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-120: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionOutageAutonomy : AllocationDecision about BlueDogRequirementsOperation::OutageAutonomy {
        source = "Retained baseline E-121; BlueDogRequirementsBasis::basisOutageAutonomy records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-121 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-121 OutageAutonomy; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-121; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::CommunicationsVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-121: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionIngressDetection : AllocationDecision about BlueDogRequirementsOperation::IngressDetection {
        source = "Retained baseline E-125; BlueDogRequirementsBasis::basisIngressDetection records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-125 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-125 IngressDetection; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-125; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::IngressResponseVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-125: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionPeriodicLogCadence : AllocationDecision about BlueDogRequirementsOperation::PeriodicLogCadence {
        source = "Retained baseline E-130; BlueDogRequirementsBasis::basisPeriodicLogCadence records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-130 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-130 PeriodicLogCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-130; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::LowEnergyRecoveryVerification; BlueDogVerificationRequirements::MissionEvidenceVerification; BlueDogVerificationRequirements::EmergencyControlVerification; BlueDogVerificationRequirements::EnvelopeTransitionVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-130: Interrupt power, reset and communications at the recording boundaries; measure lost history, timestamp uncertainty and replay behavior against the selected bound. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionLogRetention : AllocationDecision about BlueDogRequirementsOperation::LogRetention {
        source = "Retained baseline E-131; BlueDogRequirementsBasis::basisLogRetention records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-131 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-131 LogRetention; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-131; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::CommunicationsVerification; BlueDogVerificationRequirements::MissionEvidenceVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-131: Interrupt power, reset and communications at the recording boundaries; measure lost history, timestamp uncertainty and replay behavior against the selected bound. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionLogTimestampAccuracy : AllocationDecision about BlueDogRequirementsOperation::LogTimestampAccuracy {
        source = "Retained baseline E-133; BlueDogRequirementsBasis::basisLogTimestampAccuracy records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-133 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-133 LogTimestampAccuracy; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-133; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::MissionEvidenceVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-133: Interrupt power, reset and communications at the recording boundaries; measure lost history, timestamp uncertainty and replay behavior against the selected bound. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionLogInterruptionDurability : AllocationDecision about BlueDogRequirementsOperation::LogInterruptionDurability {
        source = "Retained baseline E-136; BlueDogRequirementsBasis::basisLogInterruptionDurability records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-136 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-136 LogInterruptionDurability; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-136; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::ResetRecoveryVerification; BlueDogVerificationRequirements::MissionEvidenceVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-136: Interrupt power, reset and communications at the recording boundaries; measure lost history, timestamp uncertainty and replay behavior against the selected bound. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionNavigationValidEpochs : AllocationDecision about BlueDogRequirementsOperation::NavigationValidEpochs {
        source = "Retained baseline E-140; BlueDogRequirementsBasis::basisNavigationValidEpochs records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-140 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-140 NavigationValidEpochs; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-140; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationAvailabilityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-140: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionStaleNavigationInvalidation : AllocationDecision about BlueDogRequirementsOperation::StaleNavigationInvalidation {
        source = "Retained baseline E-141; BlueDogRequirementsBasis::basisStaleNavigationInvalidation records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-141 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-141 StaleNavigationInvalidation; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-141; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationAvailabilityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-141: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionNavigationDegradedTransition : AllocationDecision about BlueDogRequirementsOperation::NavigationDegradedTransition {
        source = "Retained baseline E-142; BlueDogRequirementsBasis::basisNavigationDegradedTransition records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "E-142 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in E-142 NavigationDegradedTransition; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for E-142; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationAvailabilityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of E-142: Measure installed command/observation refresh and fault-transition latency at the declared interface; compare the selected bound with achieved control response and interacting-fault safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionReplacementDuration : AllocationDecision about BlueDogRequirementsHandling::ReplacementDuration {
        source = "Retained baseline P-107; BlueDogRequirementsBasis::basisReplacementDuration records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "P-107 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in P-107 ReplacementDuration; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for P-107; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::ServiceabilityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of P-107: Measure timed handling tasks, carried loads and setup interfaces with one adult and permitted aids; compare the selected limit with repeatability, fatigue and launch/retrieval conditions. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionSoloTransport : AllocationDecision about BlueDogRequirementsHandling::SoloTransport {
        source = "Retained baseline P-101; BlueDogRequirementsBasis::basisSoloTransport records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "P-101 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in P-101 SoloTransport; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for P-101; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::TransportabilityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of P-101: Measure timed handling tasks, carried loads and setup interfaces with one adult and permitted aids; compare the selected limit with repeatability, fatigue and launch/retrieval conditions. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionCollisionAssessmentCadence : AllocationDecision about BlueDogRequirementsSafety::CollisionAssessmentCadence {
        source = "Retained baseline S-102; BlueDogRequirementsBasis::basisCollisionAssessmentCadence records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-102 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-102 CollisionAssessmentCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-102; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::TrafficSafetyVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-102: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionAvoidanceCommandDeadline : AllocationDecision about BlueDogRequirementsSafety::AvoidanceCommandDeadline {
        source = "Retained baseline S-103; BlueDogRequirementsBasis::basisAvoidanceCommandDeadline records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-103 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-103 AvoidanceCommandDeadline; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-103; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::TrafficSafetyVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-103: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionTrafficAwarenessFault : AllocationDecision about BlueDogRequirementsSafety::TrafficAwarenessFault {
        source = "Retained baseline S-104; BlueDogRequirementsBasis::basisTrafficAwarenessFault records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-104 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-104 TrafficAwarenessFault; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-104; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::TrafficSafetyVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-104: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionBoundaryEvaluationCadence : AllocationDecision about BlueDogRequirementsSafety::BoundaryEvaluationCadence {
        source = "Retained baseline S-105; BlueDogRequirementsBasis::basisBoundaryEvaluationCadence records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-105 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-105 BoundaryEvaluationCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-105; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::OperatingBoundaryVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-105: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionBoundaryAvoidanceDeadline : AllocationDecision about BlueDogRequirementsSafety::BoundaryAvoidanceDeadline {
        source = "Retained baseline S-106; BlueDogRequirementsBasis::basisBoundaryAvoidanceDeadline records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-106 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-106 BoundaryAvoidanceDeadline; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-106; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::OperatingBoundaryVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-106: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionAbortLatchDeadline : AllocationDecision about BlueDogRequirementsSafety::AbortLatchDeadline {
        source = "Retained baseline S-110; BlueDogRequirementsBasis::basisAbortLatchDeadline records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-110 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-110 AbortLatchDeadline; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-110; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::EmergencyControlVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-110: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionRecoveryTelemetryCadence : AllocationDecision about BlueDogRequirementsSafety::RecoveryTelemetryCadence {
        source = "Retained baseline S-111; BlueDogRequirementsBasis::basisRecoveryTelemetryCadence records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-111 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-111 RecoveryTelemetryCadence; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-111; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::EmergencyControlVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-111: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionMotorIsolationDeadline : AllocationDecision about BlueDogRequirementsSafety::MotorIsolationDeadline {
        source = "Retained baseline S-112; BlueDogRequirementsBasis::basisMotorIsolationDeadline records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-112 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-112 MotorIsolationDeadline; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-112; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::EmergencyControlVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-112: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionManualControlLossShutdown : AllocationDecision about BlueDogRequirementsSafety::ManualControlLossShutdown {
        source = "Retained baseline S-114; BlueDogRequirementsBasis::basisManualControlLossShutdown records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-114 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-114 ManualControlLossShutdown; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-114; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::EmergencyControlVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-114: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionSignalingModeDeadline : AllocationDecision about BlueDogRequirementsSafety::SignalingModeDeadline {
        source = "Retained baseline S-119; BlueDogRequirementsBasis::basisSignalingModeDeadline records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-119 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-119 SignalingModeDeadline; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-119; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationConspicuityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-119: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionSignalingFaultRecording : AllocationDecision about BlueDogRequirementsSafety::SignalingFaultRecording {
        source = "Retained baseline S-120; BlueDogRequirementsBasis::basisSignalingFaultRecording records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-120 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-120 SignalingFaultRecording; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-120; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationConspicuityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-120: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionSignalingFaultReporting : AllocationDecision about BlueDogRequirementsSafety::SignalingFaultReporting {
        source = "Retained baseline S-121; BlueDogRequirementsBasis::basisSignalingFaultReporting records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "S-121 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in S-121 SignalingFaultReporting; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for S-121; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::NavigationConspicuityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of S-121: Use installed observations and achieved maneuvers in representative and adverse encounters or emergency-control faults; compare the selected latency with complete response and safety margins. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionExpiredCommandRejection : AllocationDecision about BlueDogRequirementsCommunications::ExpiredCommandRejection {
        source = "Retained baseline C-207; BlueDogRequirementsBasis::basisExpiredCommandRejection records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "C-207 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in C-207 ExpiredCommandRejection; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for C-207; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::CommandIntegrityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of C-207: Measure end-to-end telemetry or command handling under delays, reconnects and invalid/replayed input; compare the selected timing with operator interpretation and persistent qualification behavior. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionAcceptedCommandDeadline : AllocationDecision about BlueDogRequirementsCommunications::AcceptedCommandDeadline {
        source = "Retained baseline C-208; BlueDogRequirementsBasis::basisAcceptedCommandDeadline records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "C-208 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in C-208 AcceptedCommandDeadline; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for C-208; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::CommandIntegrityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of C-208: Measure end-to-end telemetry or command handling under delays, reconnects and invalid/replayed input; compare the selected timing with operator interpretation and persistent qualification behavior. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
    metadata decisionOnboardAcknowledgmentDeadline : AllocationDecision about BlueDogRequirementsCommunications::OnboardAcknowledgmentDeadline {
        source = "Retained baseline C-209; BlueDogRequirementsBasis::basisOnboardAcknowledgmentDeadline records its provisional allocation. No accepted originating value-selection trade is recorded.";
        applicability = "C-209 retains its own normative conditions and mission applicability: current/shared; selected configuration and conditions govern.";
        valueJustification = "Open: justify the actual limit in C-209 OnboardAcknowledgmentDeadline; mission motivation alone does not select that value.";
        marginBasis = "Open: record measurement uncertainty, variability and margin for C-209; no extra numerical margin is allocated by this decision record.";
        evidenceNeeded = "BlueDogVerificationRequirements::CommandIntegrityVerification; accepted configuration-specific measurements and the value-selection argument remain required.";
        owner = "Project owner; supporting assessment responsibility follows the named verification case.";
        closureAction = "Before release of C-209: Measure end-to-end telemetry or command handling under delays, reconnects and invalid/replayed input; compare the selected timing with operator interpretation and persistent qualification behavior. Record the retained or revised value, alternatives, evidence references, assumptions and acceptance disposition.";
        accepted = false;
    }
}
