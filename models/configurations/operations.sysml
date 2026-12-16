package BlueDogConfigurationOperations {
    private import ScalarValues::*;
    part def OperatingPlan {
        ref part recovery : BlueDogConfigurationRecovery::Allocation;
        ref part responsibleTeam = BlueDogOperations::team;
        attribute identifier : String;
        attribute restrictedVisibilityAdmitted : Boolean default = false;
        attribute nightOperationRequired : Boolean default = true;
        attribute limitsEstablished : Boolean default = false;
        attribute minimumVisibilityM : Real;
        attribute maximumObservationAgeS : Real;
        attribute withdrawalMarginS : Real;
        attribute retrievalBoundS : Real;
        attribute supportedExposureS : Real;
        attribute configurationFingerprint : String default = "unestablished";
        attribute softwareFingerprint : String default = "unestablished";
        attribute evidenceFingerprint : String default = "unestablished";
        attribute identityEstablished : Boolean default = false;
        attribute entryEvidenceAccepted : Boolean default = false;
        attribute recoveryDemonstrated : Boolean default = false;
        attribute personnelQualified : Boolean default = false;
        attribute securityDemonstrated : Boolean default = false;
        attribute coordinationResolved : Boolean default = false;
        attribute materialChangeReviewed : Boolean default = false;
        doc /* Evidence statuses are explicit unresolved inputs, never inferred from
         * a passed model case. Numeric limits remain unbound until supported by
         * evidence. Live resource availability and weather are separate observations.
         * Excluding planned fog operation does not remove Rule 33 sound capability
         * or obligations during unexpected exposure. Retain existing conservative
         * sound equipment/budget until a smaller sounder and contingency are justified. */
    }
    part ic01 : OperatingPlan {
        attribute :>> identifier = "IC01-GORGE-FAIR-VISIBILITY";
        ref part :>> recovery = BlueDogConfigurationRecovery::ic01;
        doc /* Onboard recovery must retain a safe path under the deterioration
         * that triggers withdrawal; impaired-sensing transit is not automatically
         * safe. Shore pickup and failed-recovery contingency remain unqualified. */
    }
    part ic02 : OperatingPlan {
        attribute :>> identifier = "IC02-GORGE-FAIR-VISIBILITY";
        ref part :>> recovery = BlueDogConfigurationRecovery::ic02;
        doc /* Geometry comparison only; no transferred IC-01 deployment acceptance. */
    }
    part ic03 : OperatingPlan {
        attribute :>> identifier = "IC03-GORGE-FAIR-VISIBILITY";
        ref part :>> recovery = BlueDogConfigurationRecovery::ic03;
    }
    part nr01 : OperatingPlan {
        attribute :>> identifier = "NR01-GORGE-FAIR-VISIBILITY";
        ref part :>> recovery = BlueDogConfigurationRecovery::nr01;
        ref part externalRecovery = BlueDogTeamRecovery::plan;
        doc /* No powered station keeping is credited. Demonstrate drift bounds,
         * early retrieval triggers, safe kayak interception and loss-of-contact
         * search. Kayak visibility/weather/night limits constrain admission too. */
    }
    dependency envelope from OperatingPlan to BlueDogRequirementsOperations::operatingEnvelope;
    dependency response from OperatingPlan to BlueDogRequirementsOperations::abortThroughRetrieval;
    dependency personnel from OperatingPlan to BlueDogRequirementsOperations::teamReadiness;
    dependency security from OperatingPlan to BlueDogRequirementsOperations::protectedControl;
    dependency evidence from OperatingPlan to BlueDogRequirementsOperations::operatingPlan;
    dependency coordination from OperatingPlan to BlueDogRequirementsOperations::deploymentCoordination;
}
