package BlueDogRegressionSurfaceState {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Input variants for native-versus-adapter comparisons. Expected results come from fresh native execution; no engineering acceptance is asserted.*/
    analysis reversal {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant reversal: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogSurfaceExecution::SeaHistory {
            in attribute windSpeedMps :>> BlueDogSurfaceExecution::SeaHistory::windSpeedMps = (8,8);
            in attribute windFromDeg :>> BlueDogSurfaceExecution::SeaHistory::windFromDeg = (270,90);
            in attribute fetchM :>> BlueDogSurfaceExecution::SeaHistory::fetchM = 8000;
            in attribute growthHours :>> BlueDogSurfaceExecution::SeaHistory::growthHours = 2;
            in attribute gravityMps2 :>> BlueDogSurfaceExecution::SeaHistory::gravityMps2 = 9.80665;
            in attribute reportMinHeightM :>> BlueDogSurfaceExecution::SeaHistory::reportMinHeightM = 0.00001;
        }
    }
    analysis constantDirection {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant constantDirection: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogSurfaceExecution::SeaHistory {
            in attribute windSpeedMps :>> BlueDogSurfaceExecution::SeaHistory::windSpeedMps = (8,8);
            in attribute windFromDeg :>> BlueDogSurfaceExecution::SeaHistory::windFromDeg = (270,270);
            in attribute fetchM :>> BlueDogSurfaceExecution::SeaHistory::fetchM = 8000;
            in attribute growthHours :>> BlueDogSurfaceExecution::SeaHistory::growthHours = 2;
            in attribute gravityMps2 :>> BlueDogSurfaceExecution::SeaHistory::gravityMps2 = 9.80665;
            in attribute reportMinHeightM :>> BlueDogSurfaceExecution::SeaHistory::reportMinHeightM = 0.00001;
        }
    }
    analysis emptyWeather {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant emptyWeather: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogSurfaceExecution::SeaHistory {
            in attribute windSpeedMps :>> BlueDogSurfaceExecution::SeaHistory::windSpeedMps = ();
            in attribute windFromDeg :>> BlueDogSurfaceExecution::SeaHistory::windFromDeg = ();
            in attribute fetchM :>> BlueDogSurfaceExecution::SeaHistory::fetchM = 8000;
            in attribute growthHours :>> BlueDogSurfaceExecution::SeaHistory::growthHours = 2;
            in attribute gravityMps2 :>> BlueDogSurfaceExecution::SeaHistory::gravityMps2 = 9.80665;
            in attribute reportMinHeightM :>> BlueDogSurfaceExecution::SeaHistory::reportMinHeightM = 0.00001;
        }
    }
    analysis wakeAtStart {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant wakeAtStart: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogSurfaceExecution::WakeStep {
            in attribute actorNames :>> BlueDogSurfaceExecution::WakeStep::actorNames = ("recreational powerboat");
            in attribute eligibleNames :>> BlueDogSurfaceExecution::WakeStep::eligibleNames = ("commercial tow","recreational powerboat","passenger vessel");
            in attribute startSeconds :>> BlueDogSurfaceExecution::WakeStep::startSeconds = (0);
            in attribute endSeconds :>> BlueDogSurfaceExecution::WakeStep::endSeconds = (200);
            in attribute rangeM :>> BlueDogSurfaceExecution::WakeStep::rangeM = (50);
            in attribute seenBefore :>> BlueDogSurfaceExecution::WakeStep::seenBefore = (false);
            in attribute activeBefore :>> BlueDogSurfaceExecution::WakeStep::activeBefore = (false);
            in attribute expiryBefore :>> BlueDogSurfaceExecution::WakeStep::expiryBefore = (0);
            in attribute seconds :>> BlueDogSurfaceExecution::WakeStep::seconds = 0;
            in attribute durationS :>> BlueDogSurfaceExecution::WakeStep::durationS = 120;
            in attribute radiusM :>> BlueDogSurfaceExecution::WakeStep::radiusM = 300;
        }
    }
    analysis wakeAtEnd {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant wakeAtEnd: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogSurfaceExecution::WakeStep {
            in attribute actorNames :>> BlueDogSurfaceExecution::WakeStep::actorNames = ("recreational powerboat");
            in attribute eligibleNames :>> BlueDogSurfaceExecution::WakeStep::eligibleNames = ("commercial tow","recreational powerboat","passenger vessel");
            in attribute startSeconds :>> BlueDogSurfaceExecution::WakeStep::startSeconds = (0);
            in attribute endSeconds :>> BlueDogSurfaceExecution::WakeStep::endSeconds = (200);
            in attribute rangeM :>> BlueDogSurfaceExecution::WakeStep::rangeM = (50);
            in attribute seenBefore :>> BlueDogSurfaceExecution::WakeStep::seenBefore = (false);
            in attribute activeBefore :>> BlueDogSurfaceExecution::WakeStep::activeBefore = (false);
            in attribute expiryBefore :>> BlueDogSurfaceExecution::WakeStep::expiryBefore = (0);
            in attribute seconds :>> BlueDogSurfaceExecution::WakeStep::seconds = 200;
            in attribute durationS :>> BlueDogSurfaceExecution::WakeStep::durationS = 120;
            in attribute radiusM :>> BlueDogSurfaceExecution::WakeStep::radiusM = 300;
        }
    }
}
