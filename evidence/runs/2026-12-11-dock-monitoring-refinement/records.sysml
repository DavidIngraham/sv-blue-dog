package MonitoringRun001 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogDockAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute gridWh : ScalarValues::Real;
        attribute dockedS : ScalarValues::Real;
        attribute successfulCaptures : ScalarValues::Integer;
        attribute failedCaptures : ScalarValues::Integer;
        attribute combinedThrustS : ScalarValues::Real;
        attribute completedObservationCircuits : ScalarValues::Integer;
        attribute mobileOpportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Integer;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T22:01:46Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; baseline; seed=20261211; stepS=15";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 335160.0;
        attribute :>> longestGapS = 15734.6159047843;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1434.4708922501468;
        attribute :>> minimumWh = 372.99245883106653;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1928.0877713666885;
        attribute :>> dockedS = 738450.0000000003;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.27708333333333335;
        attribute :>> longestGapHours = 4.370726640217861;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun002 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogDockAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute gridWh : ScalarValues::Real;
        attribute dockedS : ScalarValues::Real;
        attribute successfulCaptures : ScalarValues::Integer;
        attribute failedCaptures : ScalarValues::Integer;
        attribute combinedThrustS : ScalarValues::Real;
        attribute completedObservationCircuits : ScalarValues::Integer;
        attribute mobileOpportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Integer;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T22:02:06Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; baseline; seed=20261211; stepS=15";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 335160.0;
        attribute :>> longestGapS = 15734.617748613991;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 393.9725748215719;
        attribute :>> minimumWh = 367.8119695685559;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1239.4619650782777;
        attribute :>> dockedS = 738450.0000000002;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 825.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.27708333333333335;
        attribute :>> longestGapHours = 4.370727152392775;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun003 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogDockAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute gridWh : ScalarValues::Real;
        attribute dockedS : ScalarValues::Real;
        attribute successfulCaptures : ScalarValues::Integer;
        attribute failedCaptures : ScalarValues::Integer;
        attribute combinedThrustS : ScalarValues::Real;
        attribute completedObservationCircuits : ScalarValues::Integer;
        attribute mobileOpportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Real;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T22:02:21Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; baseline; seed=20261211; stepS=15";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 135120.0;
        attribute :>> longestGapS = 19319.612893359004;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 1827.514033658899;
        attribute :>> minimumWh = 389.24090751968646;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1610.5454212761053;
        attribute :>> dockedS = 1017585.0000000005;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 56;
        attribute :>> mobileOpportunityFraction = 0.11170634920634921;
        attribute :>> longestGapHours = 5.366559137044168;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun004 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogDockAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute gridWh : ScalarValues::Real;
        attribute dockedS : ScalarValues::Real;
        attribute successfulCaptures : ScalarValues::Integer;
        attribute failedCaptures : ScalarValues::Integer;
        attribute combinedThrustS : ScalarValues::Real;
        attribute completedObservationCircuits : ScalarValues::Integer;
        attribute mobileOpportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Real;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T22:02:36Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; baseline; seed=20261211; stepS=15";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 135120.0;
        attribute :>> longestGapS = 19304.612895041726;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 463.17363970175103;
        attribute :>> minimumWh = 387.3202026837327;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 676.6811346995551;
        attribute :>> dockedS = 1017585.0000000001;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 56;
        attribute :>> mobileOpportunityFraction = 0.11170634920634921;
        attribute :>> longestGapHours = 5.362392470844924;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun005 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogDockAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute gridWh : ScalarValues::Real;
        attribute dockedS : ScalarValues::Real;
        attribute successfulCaptures : ScalarValues::Integer;
        attribute failedCaptures : ScalarValues::Integer;
        attribute combinedThrustS : ScalarValues::Real;
        attribute completedObservationCircuits : ScalarValues::Integer;
        attribute mobileOpportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Integer;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T22:02:56Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; adverse_waves; seed=20261211; stepS=15";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 335160.0;
        attribute :>> longestGapS = 15734.6159047843;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1431.0930772870931;
        attribute :>> minimumWh = 373.89225467703295;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1927.1850919319593;
        attribute :>> dockedS = 738450.0000000002;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.27708333333333335;
        attribute :>> longestGapHours = 4.370726640217861;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun006 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogDockAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute gridWh : ScalarValues::Real;
        attribute dockedS : ScalarValues::Real;
        attribute successfulCaptures : ScalarValues::Integer;
        attribute failedCaptures : ScalarValues::Integer;
        attribute combinedThrustS : ScalarValues::Real;
        attribute completedObservationCircuits : ScalarValues::Integer;
        attribute mobileOpportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Integer;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T22:03:16Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; adverse_waves; seed=20261211; stepS=15";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 335160.0;
        attribute :>> longestGapS = 15734.617748613991;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 389.80412583906167;
        attribute :>> minimumWh = 367.8119695685559;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1238.0030172393274;
        attribute :>> dockedS = 738450.0000000002;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 825.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.27708333333333335;
        attribute :>> longestGapHours = 4.370727152392775;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun007 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogDockAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute gridWh : ScalarValues::Real;
        attribute dockedS : ScalarValues::Real;
        attribute successfulCaptures : ScalarValues::Integer;
        attribute failedCaptures : ScalarValues::Integer;
        attribute combinedThrustS : ScalarValues::Real;
        attribute completedObservationCircuits : ScalarValues::Integer;
        attribute mobileOpportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Real;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T22:03:32Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; adverse_waves; seed=20261211; stepS=15";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 135120.0;
        attribute :>> longestGapS = 19319.612893359004;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 1827.5442922245154;
        attribute :>> minimumWh = 390.01555212754596;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1610.7449832169473;
        attribute :>> dockedS = 1017585.0000000005;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 56;
        attribute :>> mobileOpportunityFraction = 0.11170634920634921;
        attribute :>> longestGapHours = 5.366559137044168;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun008 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogDockAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute gridWh : ScalarValues::Real;
        attribute dockedS : ScalarValues::Real;
        attribute successfulCaptures : ScalarValues::Integer;
        attribute failedCaptures : ScalarValues::Integer;
        attribute combinedThrustS : ScalarValues::Real;
        attribute completedObservationCircuits : ScalarValues::Integer;
        attribute mobileOpportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Real;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T22:03:47Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; adverse_waves; seed=20261211; stepS=15";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 135120.0;
        attribute :>> longestGapS = 19304.612895041726;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 461.0054407831105;
        attribute :>> minimumWh = 387.3202026837327;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 675.5608127408807;
        attribute :>> dockedS = 1017585.0000000001;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 56;
        attribute :>> mobileOpportunityFraction = 0.11170634920634921;
        attribute :>> longestGapHours = 5.362392470844924;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}
