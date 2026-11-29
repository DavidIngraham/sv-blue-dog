package BlueDogRegressionNavigationObservationFixtures {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis hiddenFactsEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM :>> BlueDogRegressionPerceptionTool::Envelope::craftRangeM = 1000;
        out attribute lowRangeM :>> BlueDogRegressionPerceptionTool::Envelope::lowRangeM = 1000;
        out attribute weedRangeM :>> BlueDogRegressionPerceptionTool::Envelope::weedRangeM = 1000;
    }
    analysis explicitFactsEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM :>> BlueDogRegressionPerceptionTool::Envelope::craftRangeM = 1000;
        out attribute lowRangeM :>> BlueDogRegressionPerceptionTool::Envelope::lowRangeM = 1000;
        out attribute weedRangeM :>> BlueDogRegressionPerceptionTool::Envelope::weedRangeM = 1000;
        out attribute observeNavigationFacts :>> BlueDogRegressionPerceptionTool::Envelope::observeNavigationFacts = true;
    }
    analysis delayedFactsEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM :>> BlueDogRegressionPerceptionTool::Envelope::craftRangeM = 1000;
        out attribute lowRangeM :>> BlueDogRegressionPerceptionTool::Envelope::lowRangeM = 1000;
        out attribute weedRangeM :>> BlueDogRegressionPerceptionTool::Envelope::weedRangeM = 1000;
        out attribute observeNavigationFacts :>> BlueDogRegressionPerceptionTool::Envelope::observeNavigationFacts = true;
        out attribute latencySeconds :>> BlueDogRegressionPerceptionTool::Envelope::latencySeconds = 2;
    }
    analysis hiddenFacts : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationConfiguration = "BlueDogRegressionNavigationObservationFixtures::hiddenFactsEnvelope";
    }
    analysis delayedFacts : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationConfiguration = "BlueDogRegressionNavigationObservationFixtures::delayedFactsEnvelope";
        out attribute observationSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationSeconds [*] = (0,1,2);
        out attribute positionXYM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::positionXYM [*] = (0,0,0,0,0,0);
        out attribute contactPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::contactPresent [*] = (true,true,true);
        out attribute factsPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::factsPresent [*] = (true,true,true);
        out attribute clearMemoryBefore :>> BlueDogRegressionNavigationIntegrationTool::Inputs::clearMemoryBefore [*] = (false,false,false);
        out attribute selectAfter :>> BlueDogRegressionNavigationIntegrationTool::Inputs::selectAfter [*] = (false,false,false);
        out attribute originalCandidate :>> BlueDogRegressionNavigationIntegrationTool::Inputs::originalCandidate [*] = (1,1,1);
        out attribute selectedCandidate :>> BlueDogRegressionNavigationIntegrationTool::Inputs::selectedCandidate [*] = (1,1,1);
    }
    analysis straight : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationConfiguration = "BlueDogRegressionNavigationObservationFixtures::explicitFactsEnvelope";
        out attribute contactObservationSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::contactObservationSeconds [*] = (1);
        out attribute warmupSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::warmupSeconds [*] = (0);
        out attribute observationSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationSeconds [*] = (1);
    }
    analysis futureTurn : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationConfiguration = "BlueDogRegressionNavigationObservationFixtures::explicitFactsEnvelope";
        out attribute contactObservationSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::contactObservationSeconds [*] = (1);
        out attribute warmupSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::warmupSeconds [*] = (0);
        out attribute actorTrackXYM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorTrackXYM [*] = (100,0,110,0,110,1000);
        out attribute observationSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationSeconds [*] = (1);
    }
    analysis assessedContext {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute context_inlandProfile : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_inlandProfile;
        out attribute context_ownKind : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_ownKind;
        out attribute context_ownExceptionalStatus : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_ownExceptionalStatus;
        out attribute context_restrictedVisibility : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_restrictedVisibility;
        out attribute context_channelContext : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_channelContext;
        out attribute context_crossingChannel : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_crossingChannel;
        out attribute context_proceedingAlongChannel : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_proceedingAlongChannel;
        out attribute context_specialRiverRulesApply : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_specialRiverRulesApply;
        out attribute context_unmodeledSpecialCircumstances : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_unmodeledSpecialCircumstances;
        out attribute context_lookoutAdequate : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_lookoutAdequate;
        out attribute context_safeSpeedSupported : String = BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_safeSpeedSupported;
    }
}
