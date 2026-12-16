package BlueDogRegressionMonitoring {
    private import ScalarValues::*;
    analysis boundaryChecks {
        subject mission = BlueDogPersistentMonitoring::mission;
        metadata regression : BlueDogRegression::Case { purpose = "Reserve crossing truncates monitoring; sensor absence resets dwell and receives no measurement credit."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute stopped : Real [4] ordered nonunique = BlueDogMonitoringAnalysis::PowerStep((60,500,60,5,10,100,1,.9,.9,100,.1,0,40,60));
        attribute boundary : Real [4] ordered nonunique = BlueDogMonitoringAnalysis::PowerStep((61,500,60,36,0,0,0,1,1,100,0,0,40,200));
        attribute missing : Real [2] ordered nonunique = BlueDogMonitoringAnalysis::Opportunity((60,600,300,1,0));
        attribute dwell : Real [2] ordered nonunique = BlueDogMonitoringAnalysis::Opportunity((60,280,300,1,1));
        objective expected {
            require constraint { stopped#(1) == 60 and stopped#(4) == 0 }
            require constraint { boundary#(1) == 60 and boundary#(4) == 100 }
            require constraint { missing#(1) == 0 and missing#(2) == 0 }
            require constraint { dwell#(1) == 340 and dwell#(2) == 40 }
        }
    }
}
