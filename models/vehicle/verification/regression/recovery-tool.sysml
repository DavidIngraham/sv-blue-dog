package BlueDogRegressionRecoveryTool {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    part specimen;
    action def Plan {
        metadata execution : AnalysisTooling::ToolExecution { toolName = "BlueDogRecoveryPlan"; uri = "bluedog://recovery/plan"; }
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
        out attribute planExists : Boolean {
            metadata AnalysisTooling::ToolVariable { name = "planExists"; }
        }
        out attribute seconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "seconds"; }
        }
        out attribute reserveWh : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "reserveWh"; }
        }
    }
    action def Integrate {
        metadata execution : AnalysisTooling::ToolExecution { toolName = "BlueDogRecoveryIntegration"; uri = "bluedog://recovery/integrate"; }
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
        out attribute outcome : String {
            metadata AnalysisTooling::ToolVariable { name = "outcome"; }
        }
        out attribute seconds : Real {
            metadata AnalysisTooling::ToolVariable { name = "seconds"; }
        }
        out attribute energyWh : Real {
            metadata AnalysisTooling::ToolVariable { name = "energyWh"; }
        }
        out attribute positionM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "positionM"; }
        }
        out attribute collision : Boolean {
            metadata AnalysisTooling::ToolVariable { name = "collision"; }
        }
        out attribute clearanceViolated : Boolean {
            metadata AnalysisTooling::ToolVariable { name = "clearanceViolated"; }
        }
        out attribute destination : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "destination"; }
        }
    }
    analysis def Inputs {
        doc /* Synthetic recovery inputs in metres, seconds, metres per second and watt-hours. Current observations take effect at ordered change times. Traffic is physical truth, without an inferred detector.*/
        subject vessel;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration : String default = "BlueDogRegressionRecoveryIntegration::Inputs";
        out attribute positionM : Real [*] ordered nonunique default = (0,0);
        out attribute currentChangeSeconds : Real [*] ordered nonunique default = (0);
        out attribute currentVelocityXY : Real [*] ordered nonunique default = (0,0);
        out attribute startSeconds : Real default = 0;
        out attribute storedEnergyWh : Real default = 100;
        out attribute capsized : Boolean default = false;
        out attribute stepSeconds : Real default = 10;
        out attribute horizonSeconds : Real default = 86400;
        out attribute dimensionsM : Real [*] ordered nonunique default = (1.2,0.5,1);
        out attribute trafficTrackSizes : Integer [*] ordered nonunique default = ();
        out attribute trafficTrackXY : Real [*] ordered nonunique default = ();
        out attribute trafficNames : String [*] ordered nonunique default = ();
        out attribute trafficStartS : Real [*] ordered nonunique default = ();
        out attribute trafficSpeedMps : Real [*] ordered nonunique default = ();
        out attribute trafficLengthM : Real [*] ordered nonunique default = ();
        out attribute trafficBeamM : Real [*] ordered nonunique default = ();
        out attribute trafficClearanceM : Real [*] ordered nonunique default = ();
        out attribute trafficStationaryS : Real [*] ordered nonunique default = ();
        out attribute trafficKinds : String [*] ordered nonunique default = ();
        out attribute trafficAisEquipped : Boolean [*] ordered nonunique default = ();
        out attribute observationConfiguration : String default = "";
    }
    comment backupObservationTransport /* A named observationConfiguration supplies a fresh backup provider; empty means no observations. The selected destination is empty when no destination exists. Planner configurations may export one scalar site or aligned ordered siteNames/sitePositionsM/accessReferences/approachReferences columns; geometry remains external.*/
}
