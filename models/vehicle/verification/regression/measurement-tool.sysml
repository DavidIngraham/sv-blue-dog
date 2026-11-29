package BlueDogRegressionMeasurementTool {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    part specimen;
    action def Ingest {
        metadata execution : AnalysisTooling::ToolExecution { toolName = "BlueDogMeasurements"; uri = "bluedog://measurements/ingest"; }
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
        out attribute averageBusW : Real {
            metadata AnalysisTooling::ToolVariable { name = "averageBusW"; }
        }
        out attribute observedPeakBusW : Real {
            metadata AnalysisTooling::ToolVariable { name = "observedPeakBusW"; }
        }
        out attribute maximumPowerSampleGapS : Real {
            metadata AnalysisTooling::ToolVariable { name = "maximumPowerSampleGapS"; }
        }
        out attribute maximumObservedLatencyS : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "maximumObservedLatencyS"; }
        }
        out attribute latencyP95S : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "latencyP95S"; }
        }
        out attribute targetPresentFrames : Integer {
            metadata AnalysisTooling::ToolVariable { name = "targetPresentFrames"; }
        }
        out attribute missedFrames : Integer {
            metadata AnalysisTooling::ToolVariable { name = "missedFrames"; }
        }
        out attribute missFraction : Real {
            metadata AnalysisTooling::ToolVariable { name = "missFraction"; }
        }
        out attribute incrementalBusW : Real {
            metadata AnalysisTooling::ToolVariable { name = "incrementalBusW"; }
        }
        out attribute remainingCandidateWh : Real {
            metadata AnalysisTooling::ToolVariable { name = "remainingCandidateWh"; }
        }
        out attribute fixedPassageCapacityLowerBoundWh : Real {
            metadata AnalysisTooling::ToolVariable { name = "fixedPassageCapacityLowerBoundWh"; }
        }
        out attribute physicalQualification : Boolean {
            metadata AnalysisTooling::ToolVariable { name = "physicalQualification"; }
        }
        out attribute hardwareSelected : Boolean {
            metadata AnalysisTooling::ToolVariable { name = "hardwareSelected"; }
        }
        out attribute evidenceType : String {
            metadata AnalysisTooling::ToolVariable { name = "evidenceType"; }
        }
    }
}
