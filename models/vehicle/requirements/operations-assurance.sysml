package BlueDogRequirementsOperations {
    private import ModelingMetadata::refinement;
    doc /* Blue Dog adopts the independent challenge's operational assurance
     * obligations. Specializations add vehicle-specific qualification conditions;
     * they do not duplicate the challenge policy or establish accepted evidence. */
    requirement def <'S-124'> OperatingEnvelope :> GorgeChallenge::DeclaredOperatingLimits {
        doc /* Blue Dog shall enforce the visibility and recovery limits of its identified Gorge operating plan. */
        comment vehicleConditions /* Current Gorge candidates exclude planned restricted-
         * visibility operation and retain night operation. Use cameras to assess
         * local visibility and automatically obtained weather data to assess the
         * remaining route. Qualify the estimator, freshness and uncertainty;
         * clear weather predictions cannot overrule an unusable local observation.
         * Establish minimum visibility from traffic detection and maneuver needs;
         * initiate withdrawal before deterioration defeats the selected retrieval
         * plan. No numeric visibility or weather-age threshold is yet accepted. */
    }
    requirement operatingEnvelope : OperatingEnvelope;
    requirement def <'S-125'> AbortThroughRetrieval :> GorgeChallenge::SafeAbortResponse {
        doc /* Blue Dog and its team shall execute the configuration-specific safety response through completed retrieval. */
        comment vehicleConditions /* IC-01/02/03 request their selected independent onboard
         * recovery path; NR-01 requests team kayak retrieval without motor enable.
         * Evaluate achieved drift/transit and traffic/boundary exposure, available
         * safety loads, delayed alerts and failed recovery, including combined
         * perception loss and communications loss. Qualification remains latched
         * off through restoration and restart until a new authorized attempt. */
    }
    requirement abortThroughRetrieval : AbortThroughRetrieval;
    requirement def <'S-126'> RecoveryReadiness :> GorgeChallenge::RecoveryMeans {
        doc /* The Blue Dog team shall establish recovery readiness for the selected candidate before departure and throughout passage. */
        comment vehicleConditions /* Use each configuration's actual recovery allocation.
         * The NR-01 two-hour safety hold is an energy-sizing hypothesis, not proof
         * of kayak response. Include safe crew access, mobilization, independent
         * localization, interception, securing and return to shore. IC candidates
         * still require shore pickup and a response to failed onboard recovery. */
    }
    requirement recoveryReadiness : RecoveryReadiness;
    requirement def <'S-127'> TeamReadiness :> GorgeChallenge::OperatorReadiness {
        doc /* The Blue Dog team shall provide the qualified personnel and coverage assigned by its operating plan. */
    }
    requirement teamReadiness : TeamReadiness;
    requirement def <'S-128'> ProtectedControl :> GorgeChallenge::CommandIntegrity {
        doc /* Blue Dog shall enforce exclusive, current command authority without overriding its persistent safety restrictions. */
        comment vehicleConditions /* Apply at shore-command ingestion and immediately
         * before dispatch. Bind command identity, session, freshness and authority
         * to the installed gateway and controller; a Boolean supplied to a native
         * logical case does not implement authentication or durable anti-replay.
         * Rejected commands neither change authority nor clear restriction state. */
    }
    requirement protectedControl : ProtectedControl;
    requirement def <'S-129'> OperatingPlan :> GorgeChallenge::NavigationEntryEvidence {
        doc /* Blue Dog entry approval shall identify the configuration, operating plan and evidence accepted for the attempt. */
        comment vehicleConditions /* Identify the candidate and source fingerprints of
         * model, controller software, configuration and accepted evidence, together
         * with personnel, recovery resources and admitted conditions. Reassess
         * affected claims after changes; a candidate name alone is not identity. */
    }
    requirement operatingPlan : OperatingPlan;
    requirement def <'S-130'> DeploymentCoordination :> GorgeChallenge::ExternalCoordination {
        doc /* The Blue Dog team shall resolve applicable external coordination and maintain its declared emergency contact through retrieval. */
    }
    requirement deploymentCoordination : DeploymentCoordination;
    #refinement dependency envelopePolicy from operatingEnvelope to GorgeChallenge::declaredOperatingLimits;
    #refinement dependency responsePolicy from abortThroughRetrieval to GorgeChallenge::safeAbortResponse;
    #refinement dependency recoveryPolicy from recoveryReadiness to GorgeChallenge::recoveryMeans;
    #refinement dependency personnelPolicy from teamReadiness to GorgeChallenge::operatorReadiness;
    #refinement dependency securityPolicy from protectedControl to GorgeChallenge::commandIntegrity;
    #refinement dependency planPolicy from operatingPlan to GorgeChallenge::navigationEntryEvidence;
    #refinement dependency coordinationPolicy from deploymentCoordination to GorgeChallenge::externalCoordination;
    dependency deploymentBasis from operatingPlan to BlueDogRequirements::regulatoryClassification;
}
