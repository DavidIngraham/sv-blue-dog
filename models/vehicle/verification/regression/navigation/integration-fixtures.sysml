package BlueDogRegressionNavigationIntegrationFixtures {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis unknownStatus : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute factsPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::factsPresent [*] = (false);
    }
    analysis trackLoss : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute positionXYM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::positionXYM [*] = (0,0,0,0,200,0);
        out attribute observationSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationSeconds [*] = (0,0,0);
        out attribute contactPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::contactPresent [*] = (true,false,true);
        out attribute factsPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::factsPresent [*] = (true,true,true);
        out attribute clearMemoryBefore :>> BlueDogRegressionNavigationIntegrationTool::Inputs::clearMemoryBefore [*] = (false,false,false);
        out attribute selectAfter :>> BlueDogRegressionNavigationIntegrationTool::Inputs::selectAfter [*] = (false,false,false);
        out attribute originalCandidate :>> BlueDogRegressionNavigationIntegrationTool::Inputs::originalCandidate [*] = (1,1,1);
        out attribute selectedCandidate :>> BlueDogRegressionNavigationIntegrationTool::Inputs::selectedCandidate [*] = (1,1,1);
    }
    analysis unknownClearance : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute positionXYM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::positionXYM [*] = (0,0,200,0);
        out attribute observationSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationSeconds [*] = (0,0);
        out attribute contactPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::contactPresent [*] = (true,true);
        out attribute factsPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::factsPresent [*] = (true,false);
        out attribute clearMemoryBefore :>> BlueDogRegressionNavigationIntegrationTool::Inputs::clearMemoryBefore [*] = (false,false);
        out attribute selectAfter :>> BlueDogRegressionNavigationIntegrationTool::Inputs::selectAfter [*] = (false,false);
        out attribute originalCandidate :>> BlueDogRegressionNavigationIntegrationTool::Inputs::originalCandidate [*] = (1,1);
        out attribute selectedCandidate :>> BlueDogRegressionNavigationIntegrationTool::Inputs::selectedCandidate [*] = (1,1);
    }
    analysis channelDuty : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute positionXYM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::positionXYM [*] = (200,0,200,0);
        out attribute observationSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationSeconds [*] = (0,0);
        out attribute contactPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::contactPresent [*] = (true,false);
        out attribute factsPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::factsPresent [*] = (true,true);
        out attribute clearMemoryBefore :>> BlueDogRegressionNavigationIntegrationTool::Inputs::clearMemoryBefore [*] = (false,false);
        out attribute selectAfter :>> BlueDogRegressionNavigationIntegrationTool::Inputs::selectAfter [*] = (false,false);
        out attribute originalCandidate :>> BlueDogRegressionNavigationIntegrationTool::Inputs::originalCandidate [*] = (1,1);
        out attribute selectedCandidate :>> BlueDogRegressionNavigationIntegrationTool::Inputs::selectedCandidate [*] = (1,1);
        out attribute context_channelContext :>> BlueDogRegressionNavigationIntegrationTool::Inputs::context_channelContext = "yes";
    }
    analysis staleApproval : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute positionXYM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::positionXYM [*] = (0,0,0,0);
        out attribute observationSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::observationSeconds [*] = (0,0);
        out attribute contactPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::contactPresent [*] = (true,false);
        out attribute factsPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::factsPresent [*] = (true,true);
        out attribute clearMemoryBefore :>> BlueDogRegressionNavigationIntegrationTool::Inputs::clearMemoryBefore [*] = (false,true);
        out attribute selectAfter :>> BlueDogRegressionNavigationIntegrationTool::Inputs::selectAfter [*] = (true,true);
        out attribute originalCandidate :>> BlueDogRegressionNavigationIntegrationTool::Inputs::originalCandidate [*] = (1,1);
        out attribute selectedCandidate :>> BlueDogRegressionNavigationIntegrationTool::Inputs::selectedCandidate [*] = (2,1);
    }
    analysis driftArrival : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute actorName :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorName = "crossing";
        out attribute actorIdentity :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorIdentity = 4;
        out attribute actorTrackXYM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorTrackXYM [*] = (-10,0,100,0);
        out attribute actorLengthM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorLengthM = 1;
        out attribute actorBeamM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorBeamM = 1;
        out attribute actorClearanceM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorClearanceM = 0;
        out attribute factsPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::factsPresent [*] = (false);
        out attribute intervalSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::intervalSeconds = 35;
        out attribute forecastSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::forecastSeconds = 35;
        out attribute headingsDeg :>> BlueDogRegressionNavigationIntegrationTool::Inputs::headingsDeg [*] = (90);
        out attribute endpointOffsetsM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::endpointOffsetsM [*] = (0,40);
        out attribute velocitiesMps :>> BlueDogRegressionNavigationIntegrationTool::Inputs::velocitiesMps [*] = (0,2);
        out attribute heldVelocityMps :>> BlueDogRegressionNavigationIntegrationTool::Inputs::heldVelocityMps [*] = (0,2);
        out attribute headingDeg :>> BlueDogRegressionNavigationIntegrationTool::Inputs::headingDeg = 90;
        out attribute permitted :>> BlueDogRegressionNavigationIntegrationTool::Inputs::permitted [*] = (true);
        out attribute segmentDurationsS :>> BlueDogRegressionNavigationIntegrationTool::Inputs::segmentDurationsS [*] = (15,20);
        out attribute segmentVelocitiesMps :>> BlueDogRegressionNavigationIntegrationTool::Inputs::segmentVelocitiesMps [*] = (0,0,0,2);
        out attribute committed :>> BlueDogRegressionNavigationIntegrationTool::Inputs::committed = true;
        out attribute useReferenceTrajectory :>> BlueDogRegressionNavigationIntegrationTool::Inputs::useReferenceTrajectory = true;
    }
    analysis candidateConflict : BlueDogRegressionNavigationIntegrationTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute actorName :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorName = "crossing";
        out attribute actorIdentity :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorIdentity = 4;
        out attribute actorTrackXYM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorTrackXYM [*] = (-10,0,100,0);
        out attribute actorLengthM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorLengthM = 1;
        out attribute actorBeamM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorBeamM = 1;
        out attribute actorClearanceM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::actorClearanceM = 0;
        out attribute factsPresent :>> BlueDogRegressionNavigationIntegrationTool::Inputs::factsPresent [*] = (false);
        out attribute intervalSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::intervalSeconds = 35;
        out attribute forecastSeconds :>> BlueDogRegressionNavigationIntegrationTool::Inputs::forecastSeconds = 35;
        out attribute headingsDeg :>> BlueDogRegressionNavigationIntegrationTool::Inputs::headingsDeg [*] = (90);
        out attribute endpointOffsetsM :>> BlueDogRegressionNavigationIntegrationTool::Inputs::endpointOffsetsM [*] = (0,40);
        out attribute velocitiesMps :>> BlueDogRegressionNavigationIntegrationTool::Inputs::velocitiesMps [*] = (0,2);
        out attribute heldVelocityMps :>> BlueDogRegressionNavigationIntegrationTool::Inputs::heldVelocityMps [*] = (0,2);
        out attribute headingDeg :>> BlueDogRegressionNavigationIntegrationTool::Inputs::headingDeg = 90;
        out attribute permitted :>> BlueDogRegressionNavigationIntegrationTool::Inputs::permitted [*] = (true);
        out attribute segmentDurationsS :>> BlueDogRegressionNavigationIntegrationTool::Inputs::segmentDurationsS [*] = (15,20);
        out attribute segmentVelocitiesMps :>> BlueDogRegressionNavigationIntegrationTool::Inputs::segmentVelocitiesMps [*] = (0,0,0,2);
    }
}
