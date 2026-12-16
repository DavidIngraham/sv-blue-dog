package MonitoringRun001 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogMonitoringAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute opportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Integer;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T20:02:05Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1209300.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.0152006173098;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9997519841269841;
        attribute :>> longestGapHours = 0.08333333333333333;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun002 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogMonitoringAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute opportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Integer;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T20:02:26Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1209300.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.0152006173098;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9997519841269841;
        attribute :>> longestGapHours = 0.08333333333333333;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun003 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogMonitoringAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute opportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Integer;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T20:02:42Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1209300.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 946.0802455570248;
        attribute :>> minimumWh = 181.47688727053378;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9997519841269841;
        attribute :>> longestGapHours = 0.08333333333333333;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun004 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogMonitoringAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute opportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Integer;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T20:02:58Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1209300.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.0152006173098;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9997519841269841;
        attribute :>> longestGapHours = 0.08333333333333333;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun005 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogMonitoringAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute opportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Real;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T20:03:19Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 229710.0;
        attribute :>> longestGapS = 18990.0;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.0152006173098;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.18990575396825396;
        attribute :>> longestGapHours = 5.275;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun006 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogMonitoringAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute opportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Real;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T20:03:40Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 156330.0;
        attribute :>> longestGapS = 19260.0;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 798.3355989131329;
        attribute :>> minimumWh = 182.38691474387824;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.12924107142857144;
        attribute :>> longestGapHours = 5.35;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun007 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogMonitoringAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute opportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Real;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T20:03:53Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 36678.34600641825;
        attribute :>> longestGapS = 883991.6539935818;
        attribute :>> circuits = 15;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 641.7961121512097;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.030322706685200273;
        attribute :>> longestGapHours = 245.55323722043937;
        attribute :>> circuitFraction = 0.26785714285714285;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun008 {
    part def AssessmentRun :> AnalysisRecords::AnalysisRun {
        attribute :>> caseName default = "BlueDogMonitoringAnalysis::Assessment";
        attribute configuration : ScalarValues::String;
        attribute horizonS : ScalarValues::Integer;
        attribute opportunityS : ScalarValues::Real;
        attribute longestGapS : ScalarValues::Real;
        attribute circuits : ScalarValues::Integer;
        attribute scheduledCircuits : ScalarValues::Integer;
        attribute motorWh : ScalarValues::Real;
        attribute minimumWh : ScalarValues::Real;
        attribute termination : ScalarValues::String;
        attribute opportunityFraction : ScalarValues::Real;
        attribute longestGapHours : ScalarValues::Real;
        attribute circuitFraction : ScalarValues::Real;
        attribute physicalEvidenceAccepted : ScalarValues::Boolean;
    }
    part Assessment_run1 : AssessmentRun {
        @AnalysisRecords::RecordedRun {
            runAt = "2026-12-11T20:04:09Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 0.0;
        attribute :>> longestGapS = 1209600.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.0152006173098;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.0;
        attribute :>> longestGapHours = 336.0;
        attribute :>> circuitFraction = 0.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}
