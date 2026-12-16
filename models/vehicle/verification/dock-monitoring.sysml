package BlueDogDockVerification {
    private import DocumentQueries::*;
    calc def Concepts :> Query {
        Project(source = WhereType(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogDockConfiguration")), type = "PartUsage", exact = true), type = "BlueDogDockConfiguration::Concept"), columns = (Column(name = "label", path = "label"), Column(name = "sail", path = "sail"), Column(name = "rigDragFactor", path = "rigDragFactor")))
    }
    verification dockCycleValidation {
        subject system = BlueDogDockMission::system;
        metadata plannedAnalysis : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::analyze; }
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Planned numerical/physical assessment: bind the exact boat/dock/payload configuration, source/runtime, installed thrust and charge measurements. Exercise both travel directions, missing observations, capture-boundary violations, timeout/retry ordering, insufficient return authority, charger loss/restoration and simultaneous sensor failure. Numerical boundary and trajectory checks do not close hardware or science acceptance. Measure capture/release and repeat cycles against independent position, power and measurement references before accepting the operating envelope. */
        objective acceptance {
            verify BlueDogDockMission::returnReserve;
            verify BlueDogDockMission::chargeInterlock;
            verify BlueDogDockMission::coverage;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    analysis boundaries {
        subject system = BlueDogDockMission::system;
        metadata regression : BlueDogRegression::Case { purpose = "Independent calm-water force addition and charging interlock boundaries; not physical dock qualification."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute combined : ScalarValues::Real [4] ordered nonunique = BlueDogDockAnalysis::Propulsion((1,0.5,20,1,40,45,0,1));
        attribute blocked : ScalarValues::Real [3] ordered nonunique = BlueDogDockAnalysis::Power((60,500,60,0,0,150,1,1,100,0,60,0));
        attribute recharge : ScalarValues::Real [3] ordered nonunique = BlueDogDockAnalysis::Power((60,500,60,0,0,150,1,1,100,0,36,1));
        objective expected {
            require constraint { combined#(1)==1 and combined#(3)==5 and combined#(4)==15 }
            require constraint { blocked#(1)==60 and blocked#(2)==0 }
            require constraint { recharge#(1)==61 and recharge#(2)==36 }
        }
    }
}
