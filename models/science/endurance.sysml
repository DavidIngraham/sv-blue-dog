package BlueDogScienceEndurance {
    private import ScalarValues::*;
    private import BlueDogScience::*;

    doc /* Owner-directed science campaign targets, 19 December 2026.
     * Apply to a declared reach, commissioned product, deployment population
     * and immutable observation schedule. No site, product, reference method,
     * cost threshold, physical suitability or water trial is approved here.
     * The challenge passage, power repeatability and reliability objectives
     * retain their separate applicability. */
    part serviceTargets {
        attribute initialHours : Integer = 72;
        attribute minimumDays : Integer = 7;
        attribute targetDays : Integer = 14;
        attribute designDays : Integer = 30;
        attribute stretchDays : Integer = 90;
        attribute deploymentPercent : Integer = 90;
        attribute coveragePercent : Integer = 95;
        attribute consecutiveMissLimit : Integer = 1;
        attribute unexpectedVisits : Integer = 1;
        attribute exposureDays : Integer = 30;
        attribute personSecondsPerRoutineVisit : Integer = 3600;
        doc /* Start at deployment after commissioning. Record elapsed wall
         * time to first required hands-on visit, first loss of valid science,
         * and first loss of protected return or recovery. The earliest limits
         * the science interval. Count the need when it occurs even if service
         * is delayed. A completed planned hands-on intervention also closes
         * the interval. Keep remote labor, automatic dock cycles, standby,
         * aborted starts, actual visits and unplanned recoveries distinct.
         * No reset or relaunch erases a gap, failure, cost or service record.
         * Right censor at last verified follow-up if no event has occurred.
         * Exclude no-lab platform runs from science exposure and credit. */
    }
    dependency basis from serviceTargets to mission;

    item def ServiceInterval {
        attribute deploymentId : String;
        attribute manifestId : String;
        attribute productId : String;
        attribute firstCause : String;
        attribute firstVisitDueS : Integer;
        attribute firstScienceLossS : Integer;
        attribute firstRecoveryLossS : Integer;
        attribute observedS : Integer;
        attribute censored : Boolean;
        attribute scheduled : Integer;
        attribute accepted : Integer;
        attribute longestMiss : Integer;
        attribute longestGapS : Integer;
        attribute unscheduledVisits : Integer;
        attribute onSitePersonS : Integer;
        attribute remotePersonS : Integer;
        doc /* Durations in seconds after commissioning and deployment. An
         * unobserved event time is unavailable, never a zero-hour failure.
         * Retain underlying visit, exposure, cost and SC-004 observation
         * journals. Report tied first causes and boundaries of every gap. */
    }
    action assessInterval {
        action bindScheduleAndCommission;
        then action retainExposure;
        then action reconcileReferences;
        then action identifyLimit;
        then action compareCampaigns;
        out item evidence : ServiceInterval;
    }
    allocate assessInterval.bindScheduleAndCommission to operations.investigator;
    allocate assessInterval.retainExposure to operations.scheduler;
    allocate assessInterval.reconcileReferences to operations.shoreReview;
    allocate assessInterval.identifyLimit to operations.dutyOperator;
    allocate assessInterval.compareCampaigns to operations.shoreReview;
    dependency recordBasis from assessInterval to pilot;
    dependency recordGoal from assessInterval to serviceTargets;

    calc def ValidCoverage {
        in scheduled : Integer;
        in accepted : Integer;
        in longestMiss : Integer;
        return meets : Boolean = scheduled > 0 and accepted >= 0 and accepted <= scheduled
            and longestMiss >= 0 and longestMiss <= scheduled - accepted
            and (accepted == scheduled or longestMiss > 0)
            and longestMiss <= serviceTargets.consecutiveMissLimit
            and 100 * accepted >= serviceTargets.coveragePercent * scheduled;
        doc /* Predeclare the denominator for each product and horizon.
         * Keep late, missed, unreviewed and failed slots. Only final
         * CreditLabWindow dispositions can count. The first lost slot over
         * the allowed count or run length ends coverage feasibility. */
    }
    calc def ScienceInterval {
        in validInstallation : Boolean;
        in completeEvidence : Boolean;
        in requestedS : Integer;
        in sustainedS : Integer;
        in scheduled : Integer;
        in accepted : Integer;
        in longestMiss : Integer;
        return meets : Boolean = validInstallation and completeEvidence and requestedS > 0
            and sustainedS >= requestedS and ValidCoverage(scheduled, accepted, longestMiss);
        doc /* Use the minimum of the three observed limits and follow-up.
         * A failure within the horizon or a censored prefix shorter than the
         * horizon cannot establish the requested duration. */
    }
    calc def CampaignFraction {
        in deployments : Integer;
        in sustained : Integer;
        return meets : Boolean = deployments > 0 and sustained >= 0 and sustained <= deployments
            and 100 * sustained >= serviceTargets.deploymentPercent * deployments;
        doc /* Report the complete cohort and separate missing follow-up.
         * A short censored record gives no numerator credit. A proportion
         * alone supplies no confidence bound or operational reliability. */
    }
    calc def InterventionRate {
        in vesselSeconds : Integer;
        in visits : Integer;
        return meets : Boolean = vesselSeconds > 0 and visits >= 0
            and visits * serviceTargets.exposureDays * 86400 <= vesselSeconds * serviceTargets.unexpectedVisits;
    }
    calc def RoutineLabor {
        in personSeconds : Integer;
        return meets : Boolean = personSeconds >= 0 and personSeconds <= serviceTargets.personSecondsPerRoutineVisit;
    }

    part sealedTrial {
        ref part parent = BlueDogScienceHull::installedLoad;
        ref part tail = BlueDogScience::options.modularKeel.tail;
        attribute identity : String = "SC-01-PV2-960-BLANK";
        attribute laboratory : String = "SEALED-BLANK";
        attribute spanM : Real = BlueDogScienceHull::installedLoad.serviceSpanM;
        attribute closureKg : Real = 0.020;
        attribute closureHighKg : Real = 0.100;
        attribute fairingDensityKgM3 : Real = 320;
        attribute payloadW : Real = 0;
        attribute probeAreaM2 : Real = 0;
        attribute trialSeconds : Real = geographicTrial.durationS;
        attribute scienceEligible : Boolean = false;
        doc /* Supervised short platform software study only. Substitute a
         * sealed unbored K1 aft cover for the cover, probe and unused lab
         * allocation, with effective stock density of the production fairing.
         * Book dry header closure and retention separately at the tail seat.
         * Isolate lab power, close the cable header and fit no fluid lines.
         * Keep the dry trunk and all safety, telemetry and storage hardware.
         * Confirm actual retention, leaks, service clearance, trim and mass
         * before use. No alteration to the normal science assembly. */
    }
    dependency blankSeat from sealedTrial to BlueDogKeels::trial;
    dependency blankInstallation from sealedTrial to BlueDogScience::options::modularKeel::tail::removableBlank;
    dependency fouling from sealedTrial to BlueDogScienceRequirements::weedShedding;
    dependency blankBoundary from sealedTrial to BlueDogScienceRequirements::modularService;
    dependency inhibitScience from sealedTrial to BlueDogScienceRequirements::labIdentity;
    dependency noDeparture from sealedTrial to BlueDogScienceRequirements::protectedReturn;

    part serviceScreen {
        ref part budget = BlueDogScienceBudget::sail;
        ref part duty = BlueDogScienceBudget::inputs;
        ref part weather = BlueDogScienceSolar::trial;
        attribute degradation : Real = 0.80;
        attribute retainedFraction : Real = BlueDogScienceSolar::trial.lossFactor;
        attribute standbyExtraW : Real = 0.45;
        attribute departureDistanceM : Real = 40;
        attribute onwardSpeedMps : Real = geographicTrial.progressMps;
        attribute flowMps : Real = 0.18;
        attribute beatFactor : Real = 0.55;
        attribute maneuverWh : Real = geographicTrial.maneuverWh;
        attribute assistedPickupHours : Real = 2;
        attribute dutyGapHours : Real = 24 / BlueDogScienceBudget::inputs.windowsPerDay;
        attribute verificationDays : Integer = 10;
        attribute cleanDays : Integer = 7;
        attribute consumableWindows : Integer = 40;
        attribute forcedOutageHours : Integer = 24;
        doc /* Illustrative sensitivities only. Include the cost of an
         * adverse upwind departure and home leg and a powered pickup wait
         * above the existing reserve, with no advance solar or dock credit.
         * Vary 80% retained capacity, hot panels and extra standby load.
         * Separate hypothetical calibration expiry, cleaning and consumable
         * limits expose the data required of a selected lab. Unknown real
         * limits, reference coverage and retrieval evidence prevent a
         * positive science or release claim regardless of stored energy. */
    }
    dependency energyBasis from serviceScreen to BlueDogScienceBudget::sail;
    dependency solarBasis from serviceScreen to BlueDogScienceSolar::trial;
    dependency referenceBasis from serviceScreen to BlueDogWetLabs::CreditLabWindow;
}
