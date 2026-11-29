package BlueDogRegressionPerceptionTool {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    part specimen;
    action def Observe {
        metadata execution : AnalysisTooling::ToolExecution { toolName = "BlueDogObservations"; uri = "bluedog://perception/observe"; }
        in attribute scenario : String {
            metadata AnalysisTooling::ToolVariable { name = "scenario"; }
        }
        in attribute expectedModelHash : String {
            metadata AnalysisTooling::ToolVariable { name = "expectedModelHash"; }
        }
        in attribute sourceSnapshot : String {
            metadata AnalysisTooling::ToolVariable { name = "snapshot"; }
        }
        out attribute executedModelHash : String {
            metadata AnalysisTooling::ToolVariable { name = "executedModelHash"; }
        }
        out attribute contactCounts : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "contactCounts"; }
        }
        out attribute contactNames : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "contactNames"; }
        }
        out attribute contactActorIndices : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "contactActorIndices"; }
        }
        out attribute contactQuerySeconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "contactQuerySeconds"; }
        }
        out attribute contactXYM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "contactXYM"; }
        }
        out attribute truthXYM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "truthXYM"; }
        }
        out attribute contactBeamM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "contactBeamM"; }
        }
        out attribute traceSampleSeconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "traceSampleSeconds"; }
        }
        out attribute traceDeliverySeconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "traceDeliverySeconds"; }
        }
        out attribute traceNames : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "traceNames"; }
        }
        out attribute traceDistanceM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "traceDistanceM"; }
        }
        out attribute contactClearanceM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "contactClearanceM"; }
        }
        out attribute truthClearanceM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "truthClearanceM"; }
        }
        out attribute nextBoundarySeconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "nextBoundarySeconds"; }
        }
        out attribute sampleCounts : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "sampleCounts"; }
        }
        out attribute providerClearanceAllowanceM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "providerClearanceAllowanceM"; }
        }
    }
    analysis def Envelope {
        doc /* Hypothetical sensor configuration: ranges/errors/clearance in metres, clocks and outage pairs in seconds, dimensionless probabilities and night range factors. No physical sensor qualification is asserted.*/
        subject vessel;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM : Real default = 100;
        out attribute lowRangeM : Real default = 100;
        out attribute weedRangeM : Real default = 100;
        out attribute cooperativeRangeM : Real default = 0;
        out attribute samplePeriodSeconds : Real default = 1;
        out attribute latencySeconds : Real default = 0;
        out attribute missProbability : Real default = 0;
        out attribute positionErrorM : Real default = 0;
        out attribute expirySeconds : Real default = 10;
        out attribute nightFactor : Real default = 1;
        out attribute randomSeed : Integer default = 0;
        out attribute night : Boolean default = false;
        out attribute dropoutIntervalsSeconds : Real [*] ordered nonunique default = ();
        out attribute clearanceAllowanceM : Real default = 0;
        out attribute observeNavigationFacts : Boolean default = false;
    }
    analysis def Inputs {
        doc /* Observation schedule for a stationary observer. Contact counts partition returned coordinates by observation; querySeconds selects when each returned track is evaluated. Empty truthScenarios retains one traffic truth configuration; otherwise name one configuration per observation with unchanged actor ordering.*/
        subject vessel;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration : String default = "BlueDogRegressionPerceptionTool::baselineEnvelope";
        out attribute observationSeconds : Real [*] ordered nonunique default = (0);
        out attribute querySeconds : Real [*] ordered nonunique default = observationSeconds;
        out attribute ownPositionM : Real [*] ordered nonunique default = (0,0);
        out attribute truthScenarios : String [*] ordered nonunique default = ();
        out attribute trafficTrackSizes : Integer [*] ordered nonunique default = (2);
        out attribute trafficTrackXY : Real [*] ordered nonunique default = (0,0,100,0);
        out attribute trafficNames : String [*] ordered nonunique default = ("target");
        out attribute trafficStartS : Real [*] ordered nonunique default = (0);
        out attribute trafficSpeedMps : Real [*] ordered nonunique default = (1);
        out attribute trafficLengthM : Real [*] ordered nonunique default = (2);
        out attribute trafficBeamM : Real [*] ordered nonunique default = (1);
        out attribute trafficClearanceM : Real [*] ordered nonunique default = (0);
        out attribute trafficStationaryS : Real [*] ordered nonunique default = (0);
        out attribute trafficKinds : String [*] ordered nonunique default = ("craft");
        out attribute trafficAisEquipped : Boolean [*] ordered nonunique default = (false);
        out attribute activationSeconds : Real [*] ordered nonunique default = ();
        out attribute reactivationSeconds : Real [*] ordered nonunique default = ();
    }
    analysis baselineEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    comment activationTransport /* activationSeconds and reactivationSeconds each contain zero or one value. Activation precedes the observation schedule; reactivation follows it and exercises the provider's actual reuse rejection. Clock/sample-count/allowance outputs have one row per observation; delivered and truth clearances share the contact rows. No acceptance is calculated by the provider.*/
}
