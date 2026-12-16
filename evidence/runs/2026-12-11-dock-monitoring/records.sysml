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
            runAt = "2026-12-11T21:50:33Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; baseline; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 334320.0;
        attribute :>> longestGapS = 15749.615824956783;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1428.4302778052513;
        attribute :>> minimumWh = 373.43592253063747;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1915.013900143683;
        attribute :>> dockedS = 742289.9999999999;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2763888888888889;
        attribute :>> longestGapHours = 4.374893284710217;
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
            runAt = "2026-12-11T21:50:48Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; baseline; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 334350.0;
        attribute :>> longestGapS = 15749.61774567429;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 395.30907268796284;
        attribute :>> minimumWh = 368.2551224951742;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1231.5527976389444;
        attribute :>> dockedS = 742260.0000000005;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 1680.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.27641369047619047;
        attribute :>> longestGapHours = 4.3748938182428585;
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
            runAt = "2026-12-11T21:51:02Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; baseline; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 134400.0;
        attribute :>> longestGapS = 19319.612908924588;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 1820.6461324573709;
        attribute :>> minimumWh = 389.3911264250407;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1607.566112425117;
        attribute :>> dockedS = 1016459.9999999998;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 56;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.366559141367941;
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
            runAt = "2026-12-11T21:51:15Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; baseline; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 134400.0;
        attribute :>> longestGapS = 19319.61289277516;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 462.7555850551948;
        attribute :>> minimumWh = 387.5026995194184;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 678.5068552284624;
        attribute :>> dockedS = 1016459.9999999999;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 56;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.366559136881989;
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
            runAt = "2026-12-11T21:51:31Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; no_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 334320.0;
        attribute :>> longestGapS = 15749.615642220044;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1312.8400748550514;
        attribute :>> minimumWh = 376.70891524459734;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1840.5378260320992;
        attribute :>> dockedS = 742290.0000000001;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2763888888888889;
        attribute :>> longestGapHours = 4.374893233950012;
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
            runAt = "2026-12-11T21:51:46Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; no_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 334350.0;
        attribute :>> longestGapS = 15749.615656144631;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 329.5077195742743;
        attribute :>> minimumWh = 375.4171277608295;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1189.9683428866294;
        attribute :>> dockedS = 742260.0000000005;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 840.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.27641369047619047;
        attribute :>> longestGapHours = 4.374893237817953;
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
            runAt = "2026-12-11T21:51:58Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; no_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 134400.0;
        attribute :>> longestGapS = 19319.61290892531;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 1739.5118550382147;
        attribute :>> minimumWh = 391.8893352566933;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1544.4316746188347;
        attribute :>> dockedS = 1016459.9999999998;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 56;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.366559141368143;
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
            runAt = "2026-12-11T21:52:12Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; no_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 134400.0;
        attribute :>> longestGapS = 19319.612896343973;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 414.1827272929166;
        attribute :>> minimumWh = 390.42649925151943;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 643.3296172920441;
        attribute :>> dockedS = 1016460.0;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 56;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.366559137873326;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun009 {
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
            runAt = "2026-12-11T21:52:28Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; adverse_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 334320.0;
        attribute :>> longestGapS = 15749.615824956783;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1425.1007885708066;
        attribute :>> minimumWh = 374.3363691606993;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1914.1412712663907;
        attribute :>> dockedS = 742290.0;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2763888888888889;
        attribute :>> longestGapHours = 4.374893284710217;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun010 {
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
            runAt = "2026-12-11T21:52:43Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; adverse_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 334350.0;
        attribute :>> longestGapS = 15749.6177298212;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 391.19882883786676;
        attribute :>> minimumWh = 368.2551224951742;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1230.1476314495574;
        attribute :>> dockedS = 742260.0000000003;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 1680.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.27641369047619047;
        attribute :>> longestGapHours = 4.374893813839222;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun011 {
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
            runAt = "2026-12-11T21:52:57Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; adverse_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 134400.0;
        attribute :>> longestGapS = 19319.612908924588;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 1820.690940037938;
        attribute :>> minimumWh = 390.1670424920128;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1607.7817700011246;
        attribute :>> dockedS = 1016459.9999999997;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 56;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.366559141367941;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun012 {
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
            runAt = "2026-12-11T21:53:10Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; adverse_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 134400.0;
        attribute :>> longestGapS = 19319.612892843586;
        attribute :>> circuits = 56;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 460.59899955286556;
        attribute :>> minimumWh = 387.5026995194184;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 677.413528123107;
        attribute :>> dockedS = 1016459.9999999999;
        attribute :>> successfulCaptures = 56;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 56;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.366559136900996;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun013 {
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
            runAt = "2026-12-11T21:53:26Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; outages; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 316410.0;
        attribute :>> longestGapS = 42239.37004740037;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1348.8928970898967;
        attribute :>> minimumWh = 375.21291754344026;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1531.377282496738;
        attribute :>> dockedS = 767369.9999999997;
        attribute :>> successfulCaptures = 53;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.26158234126984126;
        attribute :>> longestGapHours = 11.733158346500103;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun014 {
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
            runAt = "2026-12-11T21:53:42Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; outages; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 316440.00000000006;
        attribute :>> longestGapS = 39514.30647512966;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 393.9995021834404;
        attribute :>> minimumWh = 368.2551224951742;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1009.496146187983;
        attribute :>> dockedS = 767310.0000000003;
        attribute :>> successfulCaptures = 53;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 1680.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2616071428571429;
        attribute :>> longestGapHours = 10.976196243091573;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun015 {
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
            runAt = "2026-12-11T21:53:56Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; outages; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 127212.95578958711;
        attribute :>> longestGapS = 44972.061019791465;
        attribute :>> circuits = 53;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 1717.593493850842;
        attribute :>> minimumWh = 393.3809789767689;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1268.9682512588663;
        attribute :>> dockedS = 1026799.1052302041;
        attribute :>> successfulCaptures = 53;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 53;
        attribute :>> mobileOpportunityFraction = 0.10516944096361368;
        attribute :>> longestGapHours = 12.492239172164295;
        attribute :>> circuitFraction = 0.9464285714285714;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun016 {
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
            runAt = "2026-12-11T21:54:09Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; outages; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 131981.59127763094;
        attribute :>> longestGapS = 42032.717269899505;
        attribute :>> circuits = 55;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 460.0841884104015;
        attribute :>> minimumWh = 387.50269951941834;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 571.4187720455379;
        attribute :>> dockedS = 1020018.408722369;
        attribute :>> successfulCaptures = 55;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 55;
        attribute :>> mobileOpportunityFraction = 0.10911176527581923;
        attribute :>> longestGapHours = 11.675754797194307;
        attribute :>> circuitFraction = 0.9821428571428571;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun017 {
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
            runAt = "2026-12-11T21:54:22Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; capture_fault; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 29850.0;
        attribute :>> longestGapS = 1116000.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 122.14942002516658;
        attribute :>> minimumWh = 385.1730915722948;
        attribute :>> termination = "capture_attempts_exhausted_recovery_required";
        attribute :>> gridWh = 128.14058445219797;
        attribute :>> dockedS = 53009.99999999999;
        attribute :>> successfulCaptures = 4;
        attribute :>> failedCaptures = 3;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.024677579365079364;
        attribute :>> longestGapHours = 310.0;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun018 {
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
            runAt = "2026-12-11T21:54:34Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; capture_fault; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 29880.0;
        attribute :>> longestGapS = 1116000.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 7.121241214697117;
        attribute :>> minimumWh = 409.3147699595733;
        attribute :>> termination = "capture_attempts_exhausted_recovery_required";
        attribute :>> gridWh = 73.50081172007955;
        attribute :>> dockedS = 52979.99999999999;
        attribute :>> successfulCaptures = 4;
        attribute :>> failedCaptures = 3;
        attribute :>> combinedThrustS = 840.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.02470238095238095;
        attribute :>> longestGapHours = 310.0;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun019 {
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
            runAt = "2026-12-11T21:54:47Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; capture_fault; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 127200.0;
        attribute :>> longestGapS = 84000.0;
        attribute :>> circuits = 53;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 1723.9805669334287;
        attribute :>> minimumWh = 389.3911264250407;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1494.444035623672;
        attribute :>> dockedS = 1026809.9999999998;
        attribute :>> successfulCaptures = 53;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 53;
        attribute :>> mobileOpportunityFraction = 0.10515873015873016;
        attribute :>> longestGapHours = 23.333333333333332;
        attribute :>> circuitFraction = 0.9464285714285714;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun020 {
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
            runAt = "2026-12-11T21:55:00Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; capture_fault; seed=20261211; stepS=30";
        attribute :>> horizonS = 1209600;
        attribute :>> opportunityS = 127200.0;
        attribute :>> longestGapS = 84000.0;
        attribute :>> circuits = 53;
        attribute :>> scheduledCircuits = 56;
        attribute :>> motorWh = 458.2961961024266;
        attribute :>> minimumWh = 387.50269951941834;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 649.9478253415234;
        attribute :>> dockedS = 1026809.9999999999;
        attribute :>> successfulCaptures = 53;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 53;
        attribute :>> mobileOpportunityFraction = 0.10515873015873016;
        attribute :>> longestGapHours = 23.333333333333332;
        attribute :>> circuitFraction = 0.9464285714285714;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun021 {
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
            runAt = "2026-12-11T21:55:21Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; baseline; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 668640.0;
        attribute :>> longestGapS = 15749.616117409842;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 2876.810738448118;
        attribute :>> minimumWh = 367.94692767417433;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 3884.177377586358;
        attribute :>> dockedS = 1484760.000000001;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2763888888888889;
        attribute :>> longestGapHours = 4.3748933659471785;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun022 {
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
            runAt = "2026-12-11T21:55:41Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; baseline; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 668670.0;
        attribute :>> longestGapS = 15749.61774567429;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1375.183681517771;
        attribute :>> minimumWh = 360.44365110049904;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 2876.1834095915788;
        attribute :>> dockedS = 1484730.0000000002;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 1680.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2764012896825397;
        attribute :>> longestGapHours = 4.3748938182428585;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun023 {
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
            runAt = "2026-12-11T21:55:57Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; baseline; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 268800.0;
        attribute :>> longestGapS = 19319.612908955583;
        attribute :>> circuits = 112;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 3624.7130155582663;
        attribute :>> minimumWh = 389.3911264250407;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 3212.847666042335;
        attribute :>> dockedS = 2032830.0000000005;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 112;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.366559141376551;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun024 {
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
            runAt = "2026-12-11T21:56:12Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; baseline; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 268800.0;
        attribute :>> longestGapS = 19319.61290456085;
        attribute :>> circuits = 112;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 1631.93602781292;
        attribute :>> minimumWh = 381.7545865589439;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1857.9340152759128;
        attribute :>> dockedS = 2032830.0000000014;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 60.0;
        attribute :>> completedObservationCircuits = 112;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.3665591401557915;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun025 {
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
            runAt = "2026-12-11T21:56:31Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; no_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 668640.0;
        attribute :>> longestGapS = 15749.615712278981;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 2599.8812154876287;
        attribute :>> minimumWh = 376.70891524459734;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 3692.3377526494332;
        attribute :>> dockedS = 1484760.0000000007;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2763888888888889;
        attribute :>> longestGapHours = 4.3748932534108285;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun026 {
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
            runAt = "2026-12-11T21:56:49Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; no_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 668670.0;
        attribute :>> longestGapS = 15749.616036630057;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1171.6310692198686;
        attribute :>> minimumWh = 370.2972273386819;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 2734.7195832515918;
        attribute :>> dockedS = 1484729.9999999995;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 840.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2764012896825397;
        attribute :>> longestGapHours = 4.374893343508349;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun027 {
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
            runAt = "2026-12-11T21:57:03Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; no_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 268800.0;
        attribute :>> longestGapS = 19319.61290892531;
        attribute :>> circuits = 112;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 3450.854332971197;
        attribute :>> minimumWh = 391.8893352566933;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 3074.688292502194;
        attribute :>> dockedS = 2032829.9999999998;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 112;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.366559141368143;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun028 {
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
            runAt = "2026-12-11T21:57:18Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; no_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 268800.0;
        attribute :>> longestGapS = 19319.6129060652;
        attribute :>> circuits = 112;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 1510.92513677825;
        attribute :>> minimumWh = 385.73047946136137;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1760.578528450626;
        attribute :>> dockedS = 2032829.9999999986;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 60.0;
        attribute :>> completedObservationCircuits = 112;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.366559140573666;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun029 {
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
            runAt = "2026-12-11T21:57:39Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; adverse_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 668640.0;
        attribute :>> longestGapS = 15749.616117409842;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 2873.4812492136734;
        attribute :>> minimumWh = 367.94692767417433;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 3883.3047487090657;
        attribute :>> dockedS = 1484760.0000000012;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2763888888888889;
        attribute :>> longestGapHours = 4.3748933659471785;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun030 {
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
            runAt = "2026-12-11T21:57:58Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; adverse_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 668670.0;
        attribute :>> longestGapS = 15749.6177298212;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1371.0734376676917;
        attribute :>> minimumWh = 360.44365110049904;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 2874.778243402192;
        attribute :>> dockedS = 1484730.0000000002;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 1680.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2764012896825397;
        attribute :>> longestGapHours = 4.374893813839222;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun031 {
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
            runAt = "2026-12-11T21:58:14Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; adverse_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 268800.0;
        attribute :>> longestGapS = 19319.612908955583;
        attribute :>> circuits = 112;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 3624.7578231388334;
        attribute :>> minimumWh = 389.69916383160154;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 3213.0633236183426;
        attribute :>> dockedS = 2032830.0000000002;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 112;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.366559141376551;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun032 {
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
            runAt = "2026-12-11T21:58:29Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; adverse_waves; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 268800.0;
        attribute :>> longestGapS = 19319.61290456085;
        attribute :>> circuits = 112;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 1629.7794423105906;
        attribute :>> minimumWh = 381.7545865589439;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1856.8406881705573;
        attribute :>> dockedS = 2032830.0000000014;
        attribute :>> successfulCaptures = 112;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 60.0;
        attribute :>> completedObservationCircuits = 112;
        attribute :>> mobileOpportunityFraction = 0.1111111111111111;
        attribute :>> longestGapHours = 5.3665591401557915;
        attribute :>> circuitFraction = 1.0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun033 {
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
            runAt = "2026-12-11T21:58:50Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; outages; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 650730.0;
        attribute :>> longestGapS = 42239.37004740037;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 2797.273357732751;
        attribute :>> minimumWh = 367.94692767417433;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 3500.5407599394134;
        attribute :>> dockedS = 1509840.0000000012;
        attribute :>> successfulCaptures = 109;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.2689856150793651;
        attribute :>> longestGapHours = 11.733158346500103;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun034 {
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
            runAt = "2026-12-11T21:59:10Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; outages; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 650760.0;
        attribute :>> longestGapS = 39514.30647512966;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 1373.8741110132562;
        attribute :>> minimumWh = 360.44365110049904;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 2654.1267581406173;
        attribute :>> dockedS = 1509780.0000000002;
        attribute :>> successfulCaptures = 109;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 1680.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.26899801587301586;
        attribute :>> longestGapHours = 10.976196243091573;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun035 {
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
            runAt = "2026-12-11T21:59:25Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; outages; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 261612.9557895871;
        attribute :>> longestGapS = 44972.061019791465;
        attribute :>> circuits = 109;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 3521.66037695176;
        attribute :>> minimumWh = 389.69916383160205;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 2874.249804876082;
        attribute :>> dockedS = 2043169.1052302045;
        attribute :>> successfulCaptures = 109;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 109;
        attribute :>> mobileOpportunityFraction = 0.1081402760373624;
        attribute :>> longestGapHours = 12.492239172164295;
        attribute :>> circuitFraction = 0.9732142857142857;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun036 {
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
            runAt = "2026-12-11T21:59:41Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; outages; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 266381.59127763094;
        attribute :>> longestGapS = 42032.717269899505;
        attribute :>> circuits = 111;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 1629.2646311681283;
        attribute :>> minimumWh = 381.7545865589437;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1750.845932092988;
        attribute :>> dockedS = 2036388.4087223704;
        attribute :>> successfulCaptures = 111;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 60.0;
        attribute :>> completedObservationCircuits = 111;
        attribute :>> mobileOpportunityFraction = 0.11011143819346517;
        attribute :>> longestGapHours = 11.675754797194307;
        attribute :>> circuitFraction = 0.9910714285714286;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun037 {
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
            runAt = "2026-12-11T21:59:53Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; station; capture_fault; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 29850.0;
        attribute :>> longestGapS = 2325600.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 122.14942002516658;
        attribute :>> minimumWh = 385.1730915722948;
        attribute :>> termination = "capture_attempts_exhausted_recovery_required";
        attribute :>> gridWh = 128.14058445219797;
        attribute :>> dockedS = 53009.99999999999;
        attribute :>> successfulCaptures = 4;
        attribute :>> failedCaptures = 3;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.012338789682539682;
        attribute :>> longestGapHours = 646.0;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun038 {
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
            runAt = "2026-12-11T22:00:06Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; station; capture_fault; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 29880.0;
        attribute :>> longestGapS = 2325600.0;
        attribute :>> circuits = 0;
        attribute :>> scheduledCircuits = 0;
        attribute :>> motorWh = 7.121241214697117;
        attribute :>> minimumWh = 409.3147699595733;
        attribute :>> termination = "capture_attempts_exhausted_recovery_required";
        attribute :>> gridWh = 73.50081172007955;
        attribute :>> dockedS = 52979.99999999999;
        attribute :>> successfulCaptures = 4;
        attribute :>> failedCaptures = 3;
        attribute :>> combinedThrustS = 840.0;
        attribute :>> completedObservationCircuits = 0;
        attribute :>> mobileOpportunityFraction = 0.012351190476190476;
        attribute :>> longestGapHours = 646.0;
        attribute :>> circuitFraction = 0;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun039 {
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
            runAt = "2026-12-11T22:00:21Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::electric; BlueDogDockConfiguration::Inputs; transect; capture_fault; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 261600.0;
        attribute :>> longestGapS = 84000.0;
        attribute :>> circuits = 109;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 3528.0474500343444;
        attribute :>> minimumWh = 389.3911264250407;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 3099.7255892408875;
        attribute :>> dockedS = 2043180.0000000002;
        attribute :>> successfulCaptures = 109;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 0.0;
        attribute :>> completedObservationCircuits = 109;
        attribute :>> mobileOpportunityFraction = 0.10813492063492064;
        attribute :>> longestGapHours = 23.333333333333332;
        attribute :>> circuitFraction = 0.9732142857142857;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}

package MonitoringRun040 {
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
            runAt = "2026-12-11T22:00:36Z";
            tool = "v0.13.0";
            command = "";
            kind = "run";
        }
        attribute :>> caseName = "BlueDogDockAnalysis::Assessment";
        attribute :>> kind = "run";
        attribute :>> 'objective' = "satisfied";
        ref :>> 'subject' = BlueDogPersistentMonitoring::mission;
        attribute :>> subjectName = "BlueDogPersistentMonitoring::mission";
        attribute :>> configuration = "BlueDogDockConfiguration::motorSailing; BlueDogDockConfiguration::Inputs; transect; capture_fault; seed=20261211; stepS=30";
        attribute :>> horizonS = 2419200;
        attribute :>> opportunityS = 261600.0;
        attribute :>> longestGapS = 84000.0;
        attribute :>> circuits = 109;
        attribute :>> scheduledCircuits = 112;
        attribute :>> motorWh = 1627.4766388601536;
        attribute :>> minimumWh = 381.7545865589442;
        attribute :>> termination = "horizon";
        attribute :>> gridWh = 1829.3749853889713;
        attribute :>> dockedS = 2043180.0000000014;
        attribute :>> successfulCaptures = 109;
        attribute :>> failedCaptures = 0;
        attribute :>> combinedThrustS = 60.0;
        attribute :>> completedObservationCircuits = 109;
        attribute :>> mobileOpportunityFraction = 0.10813492063492064;
        attribute :>> longestGapHours = 23.333333333333332;
        attribute :>> circuitFraction = 0.9732142857142857;
        attribute :>> physicalEvidenceAccepted = false;
        part verdict1 : AnalysisRecords::VerdictRecord :> verdicts {
            attribute :>> kind = "objective";
            attribute :>> name = "cycleConsistency";
            attribute :>> status = "satisfied";
        }
    }
}
