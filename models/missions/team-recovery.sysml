package BlueDogTeamRecovery {
    private import ScalarValues::*;
    doc /* NR-01 operational recovery allocation, selected by the owner on
     * 29 November 2026. These resources remain with the team, not on the vessel.
     * Selecting a kayak plan does not establish its safe operating envelope. */
    part team {
        part members {
            doc /* Team members are responsible for monitoring, locating,
             * intercepting and retrieving NR-01 using the kayak. Named personnel,
             * training, availability and coverage remain to be assigned. */
        }
        part kayak {
            doc /* Team-operated kayak selected as the external retrieval means.
             * Kayak model, capacity for the boat, tow/lift method, flotation and
             * crew equipment require selection. No onboard mass or power credit
             * is taken for these external resources; their budgets are unassessed. */
        }
    }
    part plan {
        attribute identifier : String = "NR01-TEAM-KAYAK";
        attribute responsibleParty : String = "Blue Dog team members";
        attribute retrievalMeans : String = "Team-operated kayak";
        attribute acceptedForDeployment : Boolean = false;
        ref part operatingPlan = BlueDogConfigurationOperations::nr01;
        ref part coordinator = BlueDogOperations::team.recoveryCoordinator;
        doc /* Team members recover NR-01 after abort or completion, including
         * capsize. Monitor available telemetry and last known position; establish
         * an independent locating/search procedure for communications loss.
         * Review access/launch sites, coverage along the course, wind/current/wave
         * and darkness limits, response time, safe interception and tow/lift back
         * to accessible shore. No two-hour response guarantee is inferred from
         * the vessel's provisional safety-hold energy allocation. Do not launch
         * under conditions beyond the demonstrated team/boat recovery envelope.
         * Retrieval bounds include mobilization, independent search, interception,
         * securing and return to shore. Assess drifting without powered station
         * keeping against traffic and restricted waters throughout that interval.
         * Camera/forecast deterioration triggers early withdrawal; crew visibility,
         * darkness and weather limits apply to kayak dispatch as well as launch.
         * Loss of resources during passage invokes the declared contingency;
         * neither waiting safely nor fallback rescue is assumed demonstrated. */
        metadata issue : ModelingMetadata::Issue {
            text = "The owner has selected the recovery means, not accepted an operational procedure. Personnel, kayak capacity, access, independent localization, casualty retrieval, weather/night limits and response-time evidence remain unresolved.";
        }
    }
    action retrieveVessel {
        action locate {
            doc /* Determine current or last-known position; use the independent
             * search procedure if vessel telemetry is unavailable. */
        }
        action intercept {
            doc /* Team members use the kayak within its demonstrated conditions
             * to reach the boat without relying on onboard powered recovery. */
        }
        action secure {
            doc /* Secure the upright, flooded or capsized boat and attached parts. */
        }
        action returnToShore {
            doc /* Retrieve boat and records to the selected accessible shore. */
        }
        first locate;
        then intercept;
        then secure;
        then returnToShore;
    }
    allocate retrieveVessel to team.members;
    dependency retrievalEquipment from retrieveVessel to BlueDogTeamRecovery::team::kayak;
    dependency procedure from retrieveVessel to plan;
    dependency recoveryObligation from plan to GorgeChallenge::recoveryMeans;
    dependency casualtyCoverage from plan to GorgeChallenge::capsizeRecovery;
    dependency missionRetrieval from retrieveVessel to BlueDogMission::TransGorgeMission::recoverBoatAndData;
}
