package BlueDogRegressionSurfaceNumericsTool {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    part specimen {
        doc /* Synthetic numerical specimen; referenced design dimensions do not make its invented mass/hydro state a validated candidate.*/
    }
    action def Evaluate {
        doc /* Run a named model fixture through existing numerical providers. recordNames and recordValues preserve the requested provider fields, or the complete numeric mapping in lexical order when no fields are requested. Existing field names retain their production SI conventions. Point heights are metres; optional motion flags are empty when motion is not requested. No acceptance judgment is returned.*/
        metadata execution : AnalysisTooling::ToolExecution { toolName = "BlueDogSurfaceNumerics"; uri = "bluedog://surface/numerics"; }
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
        out attribute recordNames : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "recordNames"; }
        }
        out attribute recordValues : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "recordValues"; }
        }
        out attribute pointHeightsM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "pointHeightsM"; }
        }
        out attribute motionCovered : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "motionCovered"; }
        }
        out attribute motionContact : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "motionContact"; }
        }
        out attribute covered : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "covered"; }
        }
        out attribute speedMps : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "speedMps"; }
        }
        out attribute powerW : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "powerW"; }
        }
        out attribute seenCount : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "seenCount"; }
        }
        out attribute wakeCount : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "wakeCount"; }
        }
    }
    analysis def Inputs {
        doc /* Synthetic force-provider fixture using current referenced design dimensions and parameter assumptions with invented operating state, unit mass vector and hydro data. It checks numerical coherence, not force equilibrium or physical validation. Vector order is the generated Design/Parameters/OperatingState/MassProperties/HydroState contract. Requested fields and tolerances belong to the configured native cases.*/
        subject vessel;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute operation : String default = "surface";
        out attribute design : Real [*] ordered nonunique default = BlueDogAnalysisSizing::Inputs.referenceDesign;
        out attribute parameters : Real [*] ordered nonunique default = BlueDogAnalysisSizing::Inputs.parameterValues;
        out attribute operatingState : Real [*] ordered nonunique default = (8,1,1,2,50,4,1,-2,0);
        out attribute hydro : Real [*] ordered nonunique default = (0,0,1,2,.6,.15,.071973,.85,1.05,1.1,.55,.727);
        out attribute mass : Real [*] ordered nonunique default = (1..21)->ControlFunctions::collect { in index : Integer; 1 };
        out attribute windPolicy : Real [*] ordered nonunique default = (10,.0002,.05,8);
        out attribute shear : Boolean default = true;
        out attribute motion : Real [*] ordered nonunique default = ();
        out attribute motionOriginM : Real [*] ordered nonunique default = (0,0,0);
        out attribute requestedFields : String [*] ordered nonunique default = ();
        out attribute responseConfiguration : String default = "";
        out attribute waveHeightM : Real default = 1e-9;
        out attribute wavePeriodS : Real default = 3;
        out attribute waveWindAngleRad : Real default = 0;
        out attribute trains : Real [*] ordered nonunique default = (.2,.3,1,0);
        out attribute motionPolicy : Real [*] ordered nonunique default = (1,0,32,.35);
        out attribute geometry : Real [*] ordered nonunique default = (1.4,.5,.1,.1,.4);
        out attribute observationPointM : Real [*] ordered nonunique default = (0,0,1);
    }
    comment environmentObservations /* Environmental queries return one covered/speedMps value per model query. powerW is wave-cache-only and meaningful only where covered; seenCount/wakeCount are wake-only. Other operation columns are empty. No acceptance or numerical cache node is generated by the provider.*/
}
