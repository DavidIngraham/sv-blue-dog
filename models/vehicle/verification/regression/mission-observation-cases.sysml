package BlueDogRegressionMissionObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis Inputs {
        doc /* Synthetic short-course simulation fixture. Ordered arrays follow BlueDogAnalysisMissionSimulation::Inputs. These explicit test capabilities are not the current vessel or accepted physical evidence; Python owns continuous geometry and integration.*/
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute continueAfterAbort : Boolean = false;
        out attribute controlPeriodSeconds : Real = 10;
        out attribute gateNames : String [*] ordered nonunique = ("eastGate","westGate","westGate","eastGate");
        out attribute gateDirections : Integer [*] ordered nonunique = (-1,-1,1,1);
        out attribute gateApproachM : Real = 80;
        out attribute time : Real [*] ordered nonunique = (10,4,30,80,2,1);
        out attribute energy : Real [*] ordered nonunique = (500,500,60,5,0.01,40,0.85,0.9);
        out attribute dimensions : Real [*] ordered nonunique = (2,0.8,3);
        out attribute angles : Real [*] ordered nonunique = (0,35,45,60,90,135,180);
        out attribute speedRatios : Real [*] ordered nonunique = (0,0,0.28,0.36,0.45,0.38,0.3);
        out attribute weather : Real [*] ordered nonunique = (270,7,0.4,36,0.2,0.85,0.8,0.15,0.8,0.08,0.03,6,18,8);
    }
}
