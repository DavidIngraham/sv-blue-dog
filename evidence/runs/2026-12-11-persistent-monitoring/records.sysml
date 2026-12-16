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
            runAt = "2026-12-11T19:39:09Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1209300.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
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
            runAt = "2026-12-11T19:39:25Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1209300.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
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
            runAt = "2026-12-11T19:39:40Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1209300.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 946.0802455570062;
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
            runAt = "2026-12-11T19:39:53Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1209300.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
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
            runAt = "2026-12-11T19:40:09Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 230760.0;
        attribute :>> longestGapS = 18960.0;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.1907738095238095;
        attribute :>> longestGapHours = 5.266666666666667;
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
            runAt = "2026-12-11T19:40:26Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 140340.0;
        attribute :>> longestGapS = 19260.0;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 1085.7190834402084;
        attribute :>> minimumWh = 145.56355015667555;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.1160218253968254;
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
            runAt = "2026-12-11T19:40:38Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 36671.59384183818;
        attribute :>> longestGapS = 883968.4061581618;
        attribute :>> circuits = 15;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 641.6982097939534;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.030317124538556693;
        attribute :>> longestGapHours = 245.5467794883783;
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
            runAt = "2026-12-11T19:40:52Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 0.0;
        attribute :>> longestGapS = 1209600.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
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

package MonitoringRun009 {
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
            runAt = "2026-12-11T19:41:05Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; station; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 258900.0;
        attribute :>> longestGapS = 950400.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 273.73968447181244;
        attribute :>> termination = "left_analysis_reach";
        attribute :>> opportunityFraction = 0.2140376984126984;
        attribute :>> longestGapHours = 264.0;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun010 {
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
            runAt = "2026-12-11T19:41:18Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; station; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 270228.6624237109;
        attribute :>> longestGapS = 939071.3375762891;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 172.08457673302377;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.22340332541642768;
        attribute :>> longestGapHours = 260.853149326747;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun011 {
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
            runAt = "2026-12-11T19:41:30Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; station; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 276205.42210934154;
        attribute :>> longestGapS = 933094.5778906585;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 321.14800547946976;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.22834442965388685;
        attribute :>> longestGapHours = 259.1929383029607;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun012 {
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
            runAt = "2026-12-11T19:41:42Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; station; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 321886.7973227896;
        attribute :>> longestGapS = 887413.2026772103;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.2661101168343168;
        attribute :>> longestGapHours = 246.5036674103362;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun013 {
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
            runAt = "2026-12-11T19:41:55Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; transect; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 54840.0;
        attribute :>> longestGapS = 949020.0;
        attribute :>> circuits = 12;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 271.67767246973244;
        attribute :>> termination = "left_analysis_reach";
        attribute :>> opportunityFraction = 0.045337301587301586;
        attribute :>> longestGapHours = 263.6166666666667;
        attribute :>> circuitFraction = 0.21428571428571427;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun014 {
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
            runAt = "2026-12-11T19:42:07Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; transect; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 31980.0;
        attribute :>> longestGapS = 947820.0;
        attribute :>> circuits = 13;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 418.87063662212734;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.026438492063492063;
        attribute :>> longestGapHours = 263.28333333333336;
        attribute :>> circuitFraction = 0.23214285714285715;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun015 {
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
            runAt = "2026-12-11T19:42:19Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; transect; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 29934.503139496224;
        attribute :>> longestGapS = 948485.4968605038;
        attribute :>> circuits = 12;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 525.6091274898781;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.024747439764795157;
        attribute :>> longestGapHours = 263.46819357236217;
        attribute :>> circuitFraction = 0.21428571428571427;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun016 {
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
            runAt = "2026-12-11T19:42:31Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; transect; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 0.0;
        attribute :>> longestGapS = 1209600.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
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

package MonitoringRun017 {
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
            runAt = "2026-12-11T19:42:48Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; station; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1187400.0;
        attribute :>> longestGapS = 21900.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9816468253968254;
        attribute :>> longestGapHours = 6.083333333333333;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun018 {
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
            runAt = "2026-12-11T19:43:04Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; station; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1187400.0;
        attribute :>> longestGapS = 21900.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9816468253968254;
        attribute :>> longestGapHours = 6.083333333333333;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun019 {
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
            runAt = "2026-12-11T19:43:18Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; station; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 1187400.0;
        attribute :>> longestGapS = 21900.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 946.0802455570062;
        attribute :>> minimumWh = 181.47688727053378;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9816468253968254;
        attribute :>> longestGapHours = 6.083333333333333;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun020 {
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
            runAt = "2026-12-11T19:43:32Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; station; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 841920.0;
        attribute :>> longestGapS = 345480.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
        attribute :>> termination = "left_analysis_reach";
        attribute :>> opportunityFraction = 0.696031746031746;
        attribute :>> longestGapHours = 95.96666666666667;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun021 {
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
            runAt = "2026-12-11T19:43:48Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; transect; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 226560.0;
        attribute :>> longestGapS = 38880.0;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.1873015873015873;
        attribute :>> longestGapHours = 10.8;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun022 {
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
            runAt = "2026-12-11T19:44:04Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; transect; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 137880.0;
        attribute :>> longestGapS = 40740.0;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 1085.7190834402084;
        attribute :>> minimumWh = 145.56355015667555;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.11398809523809524;
        attribute :>> longestGapHours = 11.316666666666666;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun023 {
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
            runAt = "2026-12-11T19:44:16Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; transect; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 36671.59384183818;
        attribute :>> longestGapS = 883968.4061581618;
        attribute :>> circuits = 15;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 641.6982097939534;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.030317124538556693;
        attribute :>> longestGapHours = 245.5467794883783;
        attribute :>> circuitFraction = 0.26785714285714285;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun024 {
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
            runAt = "2026-12-11T19:44:29Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; transect; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 0.0;
        attribute :>> longestGapS = 1209600.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
        attribute :>> termination = "left_analysis_reach";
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

package MonitoringRun025 {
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
            runAt = "2026-12-11T19:44:50Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 2418900.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 280.6212776286293;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9998759920634921;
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

package MonitoringRun026 {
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
            runAt = "2026-12-11T19:45:11Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 2418900.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 280.6212776286293;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9998759920634921;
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

package MonitoringRun027 {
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
            runAt = "2026-12-11T19:45:28Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 2418900.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1873.3670799920321;
        attribute :>> minimumWh = 181.47688727053378;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9998759920634921;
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

package MonitoringRun028 {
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
            runAt = "2026-12-11T19:45:45Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; station; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 2418900.0;
        attribute :>> longestGapS = 300.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 280.6212776286293;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9998759920634921;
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

package MonitoringRun029 {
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
            runAt = "2026-12-11T19:46:06Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 431100.0;
        attribute :>> longestGapS = 18960.0;
        attribute :>> circuits = 112;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 280.6212776286293;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.17819940476190477;
        attribute :>> longestGapHours = 5.266666666666667;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun030 {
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
            runAt = "2026-12-11T19:46:27Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 287460.0;
        attribute :>> longestGapS = 19260.0;
        attribute :>> circuits = 112;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 1694.3953104310096;
        attribute :>> minimumWh = 145.56355015667555;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.11882440476190476;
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

package MonitoringRun031 {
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
            runAt = "2026-12-11T19:46:39Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 36671.59384183818;
        attribute :>> longestGapS = 2093568.4061581618;
        attribute :>> circuits = 15;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 641.6982097939534;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.015158562269278347;
        attribute :>> longestGapHours = 581.5467794883783;
        attribute :>> circuitFraction = 0.13392857142857142;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun032 {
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
            runAt = "2026-12-11T19:46:56Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; transect; baseline; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 0.0;
        attribute :>> longestGapS = 2419200.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 280.6212776286293;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.0;
        attribute :>> longestGapHours = 672.0;
        attribute :>> circuitFraction = 0.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun033 {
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
            runAt = "2026-12-11T19:47:09Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; station; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 258900.0;
        attribute :>> longestGapS = 2160000.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 273.73968447181244;
        attribute :>> termination = "left_analysis_reach";
        attribute :>> opportunityFraction = 0.1070188492063492;
        attribute :>> longestGapHours = 600.0;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun034 {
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
            runAt = "2026-12-11T19:47:22Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; station; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 270228.6624237109;
        attribute :>> longestGapS = 2148671.337576289;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 172.08457673302377;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.11170166270821384;
        attribute :>> longestGapHours = 596.853149326747;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun035 {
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
            runAt = "2026-12-11T19:47:34Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; station; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 276205.42210934154;
        attribute :>> longestGapS = 2142694.5778906583;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 321.14800547946976;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.11417221482694342;
        attribute :>> longestGapHours = 595.1929383029607;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun036 {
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
            runAt = "2026-12-11T19:47:46Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; station; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 321886.7973227896;
        attribute :>> longestGapS = 2097013.2026772103;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.1330550584171584;
        attribute :>> longestGapHours = 582.5036674103362;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun037 {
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
            runAt = "2026-12-11T19:48:00Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; transect; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 54840.0;
        attribute :>> longestGapS = 2158620.0;
        attribute :>> circuits = 12;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 271.67767246973244;
        attribute :>> termination = "left_analysis_reach";
        attribute :>> opportunityFraction = 0.022668650793650793;
        attribute :>> longestGapHours = 599.6166666666667;
        attribute :>> circuitFraction = 0.10714285714285714;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun038 {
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
            runAt = "2026-12-11T19:48:13Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; transect; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 31980.0;
        attribute :>> longestGapS = 2157420.0;
        attribute :>> circuits = 13;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 418.87063662212734;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.013219246031746032;
        attribute :>> longestGapHours = 599.2833333333333;
        attribute :>> circuitFraction = 0.11607142857142858;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun039 {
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
            runAt = "2026-12-11T19:48:30Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; transect; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 29934.503139496224;
        attribute :>> longestGapS = 2158085.4968605037;
        attribute :>> circuits = 12;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 525.6091274898781;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.012373719882397579;
        attribute :>> longestGapHours = 599.4681935723621;
        attribute :>> circuitFraction = 0.10714285714285714;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun040 {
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
            runAt = "2026-12-11T19:48:53Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; transect; calm_cloud; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 0.0;
        attribute :>> longestGapS = 2419200.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.0;
        attribute :>> longestGapHours = 672.0;
        attribute :>> circuitFraction = 0.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun041 {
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
            runAt = "2026-12-11T19:49:29Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; station; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 2397000.0;
        attribute :>> longestGapS = 21900.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 280.6212776286293;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9908234126984127;
        attribute :>> longestGapHours = 6.083333333333333;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun042 {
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
            runAt = "2026-12-11T19:50:12Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; station; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 2397000.0;
        attribute :>> longestGapS = 21900.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 280.6212776286293;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9908234126984127;
        attribute :>> longestGapHours = 6.083333333333333;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun043 {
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
            runAt = "2026-12-11T19:50:56Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; station; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 2397000.0;
        attribute :>> longestGapS = 21900.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1873.3670799920321;
        attribute :>> minimumWh = 181.47688727053378;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.9908234126984127;
        attribute :>> longestGapHours = 6.083333333333333;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun044 {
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
            runAt = "2026-12-11T19:51:57Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; station; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 841920.0;
        attribute :>> longestGapS = 1555080.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
        attribute :>> termination = "left_analysis_reach";
        attribute :>> opportunityFraction = 0.348015873015873;
        attribute :>> longestGapHours = 431.96666666666664;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun045 {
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
            runAt = "2026-12-11T19:53:23Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::sailOnly; BlueDogMonitoringConfiguration::Inputs; transect; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 426900.0;
        attribute :>> longestGapS = 38880.0;
        attribute :>> circuits = 112;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 280.6212776286293;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.17646329365079366;
        attribute :>> longestGapHours = 10.8;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun046 {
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
            runAt = "2026-12-11T19:55:00Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::hybrid; BlueDogMonitoringConfiguration::Inputs; transect; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 285000.0;
        attribute :>> longestGapS = 40740.0;
        attribute :>> circuits = 112;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 1694.3953104310096;
        attribute :>> minimumWh = 145.56355015667555;
        attribute :>> termination = "horizon";
        attribute :>> opportunityFraction = 0.11780753968253968;
        attribute :>> longestGapHours = 11.316666666666666;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun047 {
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
            runAt = "2026-12-11T19:56:35Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::solarElectric; BlueDogMonitoringConfiguration::Inputs; transect; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 36671.59384183818;
        attribute :>> longestGapS = 2093568.4061581618;
        attribute :>> circuits = 15;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 641.6982097939534;
        attribute :>> minimumWh = 60.0;
        attribute :>> termination = "reserve_reached";
        attribute :>> opportunityFraction = 0.015158562269278347;
        attribute :>> longestGapHours = 581.5467794883783;
        attribute :>> circuitFraction = 0.13392857142857142;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun048 {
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
            runAt = "2026-12-11T19:57:59Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogMonitoringAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogMonitoringConfiguration::moored; BlueDogMonitoringConfiguration::Inputs; transect; faults; seed=20261211; offsetHours=168; stepS=60";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 0.0;
        attribute :>> longestGapS = 2419200.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 0.0;
        attribute :>> minimumWh = 281.01520061726546;
        attribute :>> termination = "left_analysis_reach";
        attribute :>> opportunityFraction = 0.0;
        attribute :>> longestGapHours = 672.0;
        attribute :>> circuitFraction = 0.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "transportConsistency";
            attribute :>> status = "satisfied";
        }
    }
}
