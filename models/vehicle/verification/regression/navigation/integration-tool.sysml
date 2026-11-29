package BlueDogRegressionNavigationIntegrationTool {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    part specimen;
    action def Observe {
        metadata execution : AnalysisTooling::ToolExecution { toolName = "BlueDogNavigationIntegration"; uri = "bluedog://navigation/observed-session"; }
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
        out attribute allowed : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "allowed"; }
        }
        out attribute memory : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "memory"; }
        }
        out attribute approvalCounts : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "approvalCounts"; }
        }
        out attribute trackedApproval : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "trackedApproval"; }
        }
        out attribute vesselStatusGaps : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "vesselStatusGaps"; }
        }
        out attribute traceCounts : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "traceCounts"; }
        }
        out attribute trajectoryClear : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "trajectoryClear"; }
        }
        out attribute directClear : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "directClear"; }
        }
        out attribute contactCounts : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "contactCounts"; }
        }
        out attribute deliveredFactCounts : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "deliveredFactCounts"; }
        }
        out attribute deliveredFactNames : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "deliveredFactNames"; }
        }
        out attribute deliveredFactValues : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "deliveredFactValues"; }
        }
    }
    analysis def Inputs {
        doc /* Synthetic delivered-contact session. Position pairs and observation/event columns have one row per ordered assessment, even when times repeat. Candidate arrays share their order; endpoint offsets are relative to each position. Optional segment durations and velocities describe one candidate trajectory. All coordinates and dimensions are metres, velocities metres per second, angles degrees and times seconds. Candidate selections are one-based. clearMemoryBefore is explicit state injection for stale-approval regression, not a clearance policy. Empty segment arrays mean no piecewise forecast. Context and fact strings are the production native assessment vocabulary; factsPresent=false supplies no assessed vessel facts.*/
        subject vessel;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute positionXYM : Real [*] ordered nonunique default = (0,0);
        out attribute observationSeconds : Real [*] ordered nonunique default = (0);
        out attribute contactPresent : Boolean [*] ordered nonunique default = (true);
        out attribute factsPresent : Boolean [*] ordered nonunique default = (true);
        out attribute clearMemoryBefore : Boolean [*] ordered nonunique default = (false);
        out attribute selectAfter : Boolean [*] ordered nonunique default = (false);
        out attribute originalCandidate : Integer [*] ordered nonunique default = (1);
        out attribute selectedCandidate : Integer [*] ordered nonunique default = (1);
        out attribute intervalSeconds : Real default = 30;
        out attribute forecastSeconds : Real default = 180;
        out attribute dimensionsM : Real [*] ordered nonunique default = (1.2,0.43);
        out attribute headingsDeg : Real [*] ordered nonunique default = (0,90,270);
        out attribute endpointOffsetsM : Real [*] ordered nonunique default = (60,0,0,60,0,-60);
        out attribute velocitiesMps : Real [*] ordered nonunique default = (2,0,0,2,0,-2);
        out attribute heldVelocityMps : Real [*] ordered nonunique default = (2,0);
        out attribute headingDeg : Real default = 0;
        out attribute permitted : Boolean [*] ordered nonunique default = (true,true,true);
        out attribute committed : Boolean default = false;
        out attribute useReferenceTrajectory : Boolean default = false;
        out attribute segmentDurationsS : Real [*] ordered nonunique default = ();
        out attribute segmentVelocitiesMps : Real [*] ordered nonunique default = ();
        out attribute actorTrackXYM : Real [*] ordered nonunique default = (100,0,1000,0);
        out attribute actorName : String default = "target";
        out attribute actorIdentity : Integer default = 7;
        out attribute actorStartSeconds : Real default = 0;
        out attribute actorSpeedMps : Real default = 1;
        out attribute actorLengthM : Real default = 6;
        out attribute actorBeamM : Real default = 2;
        out attribute actorClearanceM : Real default = 20;
        out attribute context_inlandProfile : String default = "yes";
        out attribute context_ownKind : String default = "sailing";
        out attribute context_ownExceptionalStatus : String default = "no";
        out attribute context_restrictedVisibility : String default = "no";
        out attribute context_channelContext : String default = "no";
        out attribute context_crossingChannel : String default = "no";
        out attribute context_proceedingAlongChannel : String default = "no";
        out attribute context_specialRiverRulesApply : String default = "no";
        out attribute context_unmodeledSpecialCircumstances : String default = "no";
        out attribute context_lookoutAdequate : String default = "yes";
        out attribute context_safeSpeedSupported : String default = "yes";
        out attribute fact_kind : String default = "power";
        out attribute fact_inSight : String default = "yes";
        out attribute fact_exceptionalStatus : String default = "no";
        out attribute fact_underway : String default = "yes";
        out attribute fact_observationsAdequate : String default = "yes";
        out attribute fact_confinedToChannel : String default = "no";
        out attribute fact_navigatingChannel : String default = "no";
        out attribute fact_otherActionAppropriate : String default = "no";
        out attribute fact_giveWayAloneSufficient : String default = "yes";
        out attribute fact_source : String default = "Explicit synthetic observation assumptions; not inferred from future motion";
        out attribute observationConfiguration : String default = "";
        out attribute contactObservationSeconds : Real [*] ordered nonunique default = observationSeconds;
        out attribute warmupSeconds : Real [*] ordered nonunique default = ();
        out attribute warmupPositionM : Real [*] ordered nonunique default = (0,0);
    }
    comment samplingContract about BlueDogRegressionNavigationIntegrationTool::Observe /* Sampling and assessment clocks are independent. Warmup observations initialize the provider and are discarded. contactCounts partitions deliveries by assessment; deliveredFactCounts partitions lexically sorted fact name/value columns by contact. Empty facts are unknown, never inherited from truth. A provider assigns actor identities by supplied list position.*/
}
