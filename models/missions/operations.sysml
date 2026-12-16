package BlueDogOperations {
    private import ScalarValues::*;
    doc /* Operating responsibilities extend from admission through retrieval.
     * No named personnel, regulatory approval, visibility calibration or physical
     * recovery acceptance is invented by this allocation. */
    part team {
        part lead { doc /* Owns the configuration-specific operating plan, personnel
         * readiness, launch decision and impact review after material changes. */ }
        part dutyOperator { doc /* Monitors hazards and equipment health, performs
         * explicit handovers and commands emergency intervention when needed.
         * Names, staffing coverage and competence evidence remain unassigned. */ }
        part recoveryCoordinator { doc /* Confirms recovery resources and access,
         * monitors availability and coordinates independent search and retrieval. */ }
        part emergencyContact { doc /* Contact reachable by authorities and other
         * waterway users through retrieval. Identity and contact details unresolved. */ }
    }
    action approveDeparture {
        doc /* Review the current operating-plan assessment, applicable approvals,
         * weather and local observations, team availability and recovery resources.
         * Record the responsible lead's decision for the identified configuration. */
    }
    action maintainCoverage {
        doc /* Reassess observation quality, weather, operator coverage and recovery
         * availability. A handover transfers acknowledged exclusive authority;
         * inability to preserve required safety invokes the allocated response. */
    }
    action coordinateRecovery {
        doc /* Track the achieved response through retrieval. For NR-01 mobilize
         * kayak resources and use the independent search plan when contact is lost.
         * For IC candidates confirm shore capture and pickup; assess failed onboard
         * recovery separately. A rescue resource must not enter unsafe conditions. */
    }
    action coordinateAuthorities {
        doc /* Determine applicable notices and authorizations, record dispositions,
         * maintain emergency contact and comply with actual operating restrictions.
         * No external notification is sent by executing this descriptive action. */
    }
    allocate approveDeparture to team.lead;
    allocate maintainCoverage to team.dutyOperator;
    allocate coordinateRecovery to team.recoveryCoordinator;
    allocate coordinateAuthorities to team.emergencyContact;
    dependency admissionRule from approveDeparture to BlueDogRequirementsOperations::operatingPlan;
    dependency personnelRule from maintainCoverage to BlueDogRequirementsOperations::teamReadiness;
    dependency recoveryRule from coordinateRecovery to BlueDogRequirementsOperations::recoveryReadiness;
    dependency coordinationRule from coordinateAuthorities to BlueDogRequirementsOperations::deploymentCoordination;
    dependency kayakExecution from coordinateRecovery to BlueDogTeamRecovery::retrieveVessel;
}
