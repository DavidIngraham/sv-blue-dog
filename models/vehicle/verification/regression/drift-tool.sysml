package BlueDogRegressionDriftTool {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    action def Integrate {
        metadata execution : AnalysisTooling::ToolExecution { toolName = "BlueDogDriftIntegration"; uri = "bluedog://recovery/drift"; }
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
        out attribute termination : String {
            metadata AnalysisTooling::ToolVariable { name = "termination"; }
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
        out attribute energyExhausted : Boolean {
            metadata AnalysisTooling::ToolVariable { name = "energyExhausted"; }
        }
    }
    analysis def Inputs {
        doc /* Synthetic post-abort current advection, with no rescue or station-keeping credit. Positions/bounds/dimensions are metres, clocks seconds, current m/s, energy Wh and essential demand W. Traffic is consequence-assessment truth, not qualified sensor capability. Windage, capsize drift and shore-impact physics remain uncorrelated.*/
        subject vessel;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute waterBoundsM : Real [*] ordered nonunique default = (-10,-10,10,10);
        out attribute positionM : Real [*] ordered nonunique default = (0,0);
        out attribute currentChangeSeconds : Real [*] ordered nonunique default = (0);
        out attribute currentVelocityXY : Real [*] ordered nonunique default = (1,0);
        out attribute startSeconds : Real default = 0;
        out attribute storedEnergyWh : Real default = 0.001;
        out attribute stepSeconds : Real default = 1;
        out attribute horizonSeconds : Real default = 30;
        out attribute essentialW : Real default = 36;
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
    }
}
