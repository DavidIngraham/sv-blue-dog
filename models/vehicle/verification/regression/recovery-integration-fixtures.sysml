package BlueDogRegressionRecoveryIntegration {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Input variants for native-versus-adapter comparisons. Expected results come from fresh native execution; no engineering acceptance is asserted.*/
    analysis Inputs {
        doc /* Synthetic test water rectangle and pickup point, not an approved refuge or a measured propulsion capability. SI units; capability ordering follows speed, motor power, essential power, uncertainty, arrival allowance, capsized speed and capsized motor power.*/
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute waterBoundsM : Real [4] ordered nonunique = (-1500,-500,500,500);
        out attribute sitePositionM : Real [2] ordered nonunique = (0,400);
        out attribute capability : Real [7] ordered nonunique = (2,50,8,1.2,2,1,60);
        out attribute segmentDistanceM : Real = 300;
        out attribute segmentUnit : Real [2] ordered nonunique = (1,0);
        out attribute compensableCurrentMps : Real [2] ordered nonunique = (-0.4,1.2);
        out attribute adverseCurrentMps : Real [2] ordered nonunique = (-2,0);
        out attribute crossCurrentMps : Real [2] ordered nonunique = (0,2);
        out attribute siteName : String = "synthetic pickup";
        out attribute accessReference : String = "synthetic access case";
        out attribute approachReference : String = "synthetic approach case";
    }
    analysis compensableCurrent {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant compensableCurrent: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute actual : Real [4] ordered nonunique = MarineRecoveryCalculations::Segment((Inputs.segmentDistanceM,Inputs.capability#(1),Inputs.compensableCurrentMps#(1),-Inputs.compensableCurrentMps#(2),Inputs.capability#(2),Inputs.capability#(3),Inputs.capability#(4)));
    }
    analysis adverseCurrentAtAuthority {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant adverseCurrentAtAuthority: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute actual : Real [4] ordered nonunique = MarineRecoveryCalculations::Segment((Inputs.segmentDistanceM,Inputs.capability#(1),Inputs.adverseCurrentMps#(1),-Inputs.adverseCurrentMps#(2),Inputs.capability#(2),Inputs.capability#(3),Inputs.capability#(4)));
    }
    analysis crossCurrentAtAuthority {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant crossCurrentAtAuthority: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute actual : Real [4] ordered nonunique = MarineRecoveryCalculations::Segment((Inputs.segmentDistanceM,Inputs.capability#(1),Inputs.crossCurrentMps#(1),-Inputs.crossCurrentMps#(2),Inputs.capability#(2),Inputs.capability#(3),Inputs.capability#(4)));
    }
}
