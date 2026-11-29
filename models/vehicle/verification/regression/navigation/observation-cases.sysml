package BlueDogRegressionNavigationObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis factsTravelWithObservations {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic navigation observation boundary: factsTravelWithObservations";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { hiddenFacts.executedModelHash == executionModelHash }
            require constraint { delayedFacts.executedModelHash == executionModelHash }
            require constraint { hiddenFacts.contactCounts == (1) }
            require constraint { hiddenFacts.deliveredFactCounts == (0) }
            require constraint { SequenceFunctions::size(hiddenFacts.deliveredFactNames) == 0 }
            require constraint { SequenceFunctions::size(hiddenFacts.deliveredFactValues) == 0 }
            require constraint { delayedFacts.contactCounts == (0,0,1) }
            require constraint { delayedFacts.deliveredFactCounts == (10) }
            require constraint { delayedFacts.deliveredFactNames == ("confinedToChannel","exceptionalStatus","giveWayAloneSufficient","inSight","kind","navigatingChannel","observationsAdequate","otherActionAppropriate","source","underway") }
            require constraint { delayedFacts.deliveredFactValues == (BlueDogRegressionNavigationObservationFixtures::delayedFacts.fact_confinedToChannel,BlueDogRegressionNavigationObservationFixtures::delayedFacts.fact_exceptionalStatus,BlueDogRegressionNavigationObservationFixtures::delayedFacts.fact_giveWayAloneSufficient,BlueDogRegressionNavigationObservationFixtures::delayedFacts.fact_inSight,BlueDogRegressionNavigationObservationFixtures::delayedFacts.fact_kind,BlueDogRegressionNavigationObservationFixtures::delayedFacts.fact_navigatingChannel,BlueDogRegressionNavigationObservationFixtures::delayedFacts.fact_observationsAdequate,BlueDogRegressionNavigationObservationFixtures::delayedFacts.fact_otherActionAppropriate,BlueDogRegressionNavigationObservationFixtures::delayedFacts.fact_source,BlueDogRegressionNavigationObservationFixtures::delayedFacts.fact_underway) }
        }
        action hiddenFacts : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationObservationFixtures::hiddenFacts";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
        action delayedFacts : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationObservationFixtures::delayedFacts";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis futureTruthCannotChangePermission {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic navigation observation boundary: futureTruthCannotChangePermission";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { straight.executedModelHash == executionModelHash }
            require constraint { futureTurn.executedModelHash == executionModelHash }
            require constraint { straight.contactCounts == (1) }
            require constraint { futureTurn.contactCounts == (1) }
            require constraint { SequenceFunctions::size(straight.allowed) == 3 }
            require constraint { straight.allowed == futureTurn.allowed }
            require constraint { straight.deliveredFactValues == futureTurn.deliveredFactValues }
        }
        action straight : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationObservationFixtures::straight";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
        action futureTurn : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationObservationFixtures::futureTurn";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
}
