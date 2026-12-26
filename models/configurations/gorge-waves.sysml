package BlueDogGorgeWaves {
    private import ScalarValues::*;

    part regionalForcing {
        doc /* Virtual exposure at six SC-01 departures. Use the declared
         * station episodes with hourly winds ending at their nominal UTC.
         * The incoming band develops west of Spring Creek Hatchery and travels
         * through the charted river. The external Hatchery simulator supplies
         * mature spectral targets, not observed wave heights or launch limits.
         * Imported winds, directional overlap, chart depth bands and uniform
         * flow are trial assumptions. No chart update, survey or release. */
        attribute configurationId : String = BlueDogScienceHull::gorgeCandidate.configurationId;
        attribute manifest : String = BlueDogScience::bridgeToLyle.sourceManifest;
        attribute gravity : Real = BlueDogScienceHull::structuralScreen.gravity;
        attribute stationHours : Integer = 10;
        attribute eastCurrentMps : Real = -0.18;
        attribute sourceLatitudeDeg : Real = 45.72271684969672;
        attribute sourceLongitudeDeg : Real = -121.55808258057;
        attribute breezeHistory : String = "Gorge breeze";
        attribute blowHistory : String = "Gorge blow";
        attribute breezeReference : String = "Hatchery marginal";
        attribute blowReference : String = "Hatchery classic";

        doc /* Dry calm and Light share a lighter local wind over the breeze
         * history. Use the unscaled fetch- and duration-limited period from
         * the breeze history at each release. The lighter local wind acts
         * at the receiver. Impose both significant heights there in metres.
         * Light dry changes rain alone. */
        attribute lightWindMps : Real = 3;
        attribute dryLocalM : Real = 0.03;
        attribute dryIncomingM : Real = 0.02;
        attribute lightLocalM : Real = 0.08;
        attribute lightIncomingM : Real = 0.05;

        doc /* Gorge retains the breeze history with a specified local height
         * and an exposed incoming height before shelter. Swell uses the
         * blow history with the specified final hour for both local growth
         * and the incoming band.
         * Use the unscaled fetch- and duration-limited peak and height at
         * each frequency's release time. The reference supplies band shape
         * and spreading only. No imposed stress height or period. */
        attribute gorgeLocalM : Real = 0.12;
        attribute gorgeExposedM : Real = 0.21;
        attribute swellWindMps : Real = 10;
    }
    part windIntegrity {
        doc /* Virtual 960 mm fleet trial. Use the recovery angle as the
         * heel threshold. Require sustained same-side heel, recent strong
         * W1G wind, measured wing exposure and fresh attitude for a high
         * load indication. Wave roll alone supplies no wind vector. */
        attribute heelPersistenceMs : Integer = 300;
        attribute windExpiryMs : Integer = 2000;
    }
    part rollObserver {
        doc /* SC-01 960 mm full and blank PV2 virtual fits only. VC1
         * estimates the mean signed aerodynamic roll moment about CG
         * over consecutive V2 captures. Positive lowers starboard. Use
         * installed nominal inertia and measured motion only. The gains
         * absorb water reactions and restoring effects in simulated Hold
         * departures. The deadband is the rounded-up 99th percentile of
         * absolute error at Mosier, with no guarantee outside the sample.
         * Diagnostic only. Never supply heading, wind speed, drive grants,
         * extensions of wind validity or science observations from torque. */
        attribute windowMs : Integer = 300;
        attribute maxAgeMs : Integer = 150;
        attribute inertiaScale : Real = 0.4644;
        attribute rightingNm : Real = 5.8353;
        attribute cubicNm : Real = -2.5761;
        attribute dampingNms : Real = 4.0677;
        attribute lateralKgM : Real = -1.3444;
        attribute verticalKgM : Real = 3.829;
        attribute yawNms : Real = -0.5086;
        attribute yawKgM2 : Real = 0.14;
        attribute deadbandNm : Real = 5.5;
        doc /* If the heel-weighted vertical acceleration correction alone
         * consumes this fraction of the deadband, withhold a signed load
         * indication until a complete clear window has elapsed. Retain the
         * raw estimate for residual scoring. Virtual interference screen. */
        attribute verticalFraction : Real = 0.5;
    }
    verification def IndependentRollLoad {
        doc /* Disable W1G from launch. Compare against the simulated sail
         * moment over identical capture windows, keeping truth downstream.
         * Fit at the first three starts and score separately at Memaloose
         * and Lyle. Compare against heel alone. Include calm wind under
         * swell, loaded wings on both sides and both installed payloads.
         * Count wrong directions and low-load false indications after
         * the wave screen on fresh seeds. Clear at boot, invalid
         * navigation, tilt exit or missed IMU capture. Exercise concurrent
         * wind and IMU loss. Verify no change to wind age or authority. */
    }
    dependency independentEstimate from IndependentRollLoad to rollObserver;
    dependency fittedInertia from rollObserver to BlueDogScienceHull::gorgeCandidate;
    dependency isolatedLoad from rollObserver to windIntegrity;
    part stabilityTrial {
        doc /* Isolated virtual control comparison. Coefficients and sensor
         * uncertainties are trial assumptions only. Use the installed
         * inertia, nominal shaft rates and sail geometry of the selected fit.
         * Reference replaces the head with ideal apparent wind at the rig.
         * Diverse adds a noisy two-axis rig sensor with independent misses
         * to W1G. Shared mast power and common wind outage inhibit both.
         * Balance approximates compensated mast bending about the roll axis.
         * Maintain separate capture ages. Limit commands to an existing sail
         * grant. Compare restricted stabilization proposals without applying
         * them when the grant is absent. No science or departure credit. */
        attribute horizonMs : Integer = 600;
        attribute stepMs : Integer = 100;
        attribute windNoiseMps : Real = 0.35;
        attribute windBiasMps : Real = 0.15;
        attribute windLoss : Real = 0.1;
        attribute loadNoiseNm : Real = 0.6;
        attribute loadBiasNm : Real = 0.25;
        attribute auxiliaryW : Real = 0.06;
        attribute loadW : Real = 0.05;
        attribute rollStiffnessNm : Real = 9;
        attribute rollDampingNms : Real = 3.8;
        attribute uncertaintyMps2 : Real = 1.5;
        attribute releaseLimitMs : Integer = 2000;
    }
    verification def CompareStability {
        doc /* Pair route, start, forcing, faults and seed. Separate sensor,
         * launch and predictive control effects. Score no grant, domain
         * exit, stale stop, heel, progress, energy, steering saturation and
         * finish separately. Challenge simultaneous faults and resets.
         * Withhold a staged release until fresh observations and a valid
         * grant. A release timeout precludes starting. Vary wave encounter,
         * payload and installed rig. Seek measured dynamic calibration and
         * independent validation before changing the authority policy.
         * Compare ordinary sailing and jibes under the same grant, sensor
         * freshness, traffic and manual control exclusions. Keep heading,
         * maneuver completion and timeout with the route controller. Score
         * peak heel over the next horizon and submerged rudder area at
         * 300 ms against withheld plant outputs. Repeat near the apparent
         * limits with new wave draws. Separate incomplete turns and timeouts.*/
    }
    dependency exerciseController from CompareStability to stabilityTrial;
    dependency stabilityFit from stabilityTrial to BlueDogScienceHull::gorgeCandidate;
    dependency motionDiagnostic from stabilityTrial to rollObserver;
    dependency existingAuthority from stabilityTrial to windIntegrity;
    verification def FleetWindIntegrity {
        doc /* Compare paired departures with and without roll support.
         * VC1 projects the last accepted horizontal vector to the moving
         * rig. Record its original capture, shaft exposure, heel, rate and
         * acoustic flow angle. Never renew W1G timing from motion or count
         * an inferred load as a science observation. After targetResponseS
         * without a solution withdraw both drives. Only an established
         * high-load route with clear scan, intact non-wind observations,
         * reserve and checked passive drift may await reacquisition up to
         * windExpiryMs from capture. Check current tilt and project roll
         * and pitch through one command lease before and throughout the
         * wait. Reject a projected tilt-domain exit. A falling heel can
         * follow successful feathering and cannot renew the timer.
         * Require fresh direct wind for another grant.
         * Explicit invalidation, hazard, expiry or a concurrent fault
         * precludes waiting. Retain first fault and clear inference at boot.
         * Challenge waves alone, opposite rolls, wrong shaft orientation,
         * failed head, conflicting observations, reset and return of wind.
         * Score lost authority, recovered gaps, tilt, conditional projection
         * errors and progress separately. No physical operating credit. */
    }
    dependency windIntegrityTrial from FleetWindIntegrity to windIntegrity;
    dependency installedHead from windIntegrity to BlueDogScienceHull::gorgeCandidate;
    dependency windLimits from windIntegrity to BlueDogScienceHull::gorgeTrial;
    dependency chart from regionalForcing to BlueDogScience::bridgeToLyle;
    dependency forcing from regionalForcing to BlueDogScienceHull::gorgeTrial;
    dependency fit from regionalForcing to BlueDogScienceHull::gorgeCandidate;
    part compactStudy {
        doc /* Virtual derivatives of SC-01-PV2-960. Hold overall length including swept steering, vary beam in hull increments, check PV2 edge clearance and compare matched departures. Drive planning watts above enabled floor are assumed full-rate increments plus a hold allowance. Limit predicted mean and peak within eligible grants. Preserve protected return, recovery and initial reserve. No hardware, service or launch credit.*/
        attribute maxLengthM : Real = BlueDogScienceRequirements::maximumOverallLengthM;
        attribute armM : Real = 0.46;
        attribute beamSteps : Integer = 6;
        attribute peakW : Real = 5;
        attribute meanW : Real = 1.65;
        attribute wingW : Real = 3;
        attribute helmW : Real = 2.25;
        attribute holdW : Real = 0.35;
        attribute edgeM : Real = 0.006;
        attribute stepM : Real = 0.005;
        attribute sweptRadiusM : Real = 0.138741;
        attribute deepSteps : Real = 2;
    }
    part reachStudy {
        doc /* Simulation only. Apply compactStudy limits to a constant-chord wing with three spans up to the intermediate fit and three mast stations around the parent. Predict signed thrust and rudder flow, anticipate unloading, and compare a bounded alternating reach with direct guidance under unchanged authority and energy limits. Pair light and moderate forcing with the regional swell challenge. Check progress, arrival, reserve and solar windows. No fit approval or route credit.*/
        attribute minSpanM : Real = 0.72;
        attribute mastStepM : Real = 0.06;
        attribute reachDeg : Real = 20;
        attribute leadS : Real = 0.45;
        attribute lightMps : Real = 4;
        attribute midMps : Real = 7;
        attribute lightHsM : Real = 0.06;
        attribute midHsM : Real = 0.14;
        attribute deadlineS : Real = 150;
        attribute legM : Real = 80;
    }
    part featherStudy {
        doc /* Virtual fixed-wing comparison under reachStudy on the direct course. Optimize continuous shaft angle and helm within existing grants, preserving steering speed. Apply the same lateral force to roll and yaw with opposite moment signs. Compare lower, regional and higher winds independently of both wave component heights at six sites. Use minimumFinishes per six-site draw on both repeat draws as a screening indicator only. Keep admission, sensing, reserve, turn and finish criteria unchanged. No launch or hardware credit.*/
        attribute beamM : Real = 0.53;
        attribute bladeM : Real = 0.2;
        attribute wingSpanM : Real = 0.84;
        attribute mastXM : Real = 0.165;
        attribute pressureSpeedMps : Real = 6.5;
        attribute steerageMps : Real = 0.65;
        attribute windStepMps : Real = 2;
        attribute waveStepFraction : Real = 0.25;
        attribute minimumFinishes : Integer = 5;
    }
    part yawStudy {
        doc /* Direct fixed-wing simulation under featherStudy. Compare both prior pilots with a constraint on cumulative positive sail work about body yaw over each prediction. Allow a bounded turn from actual heading demand. Prefer a feasible correction, otherwise minimize forecast excess and report the shortfall. Estimate shaft velocity from successive status captures and use installed drive time constants and backlash. Retain power, reserve and all supervisor exclusions. Evaluate matched departures and repeat on unused phases before claiming any gain. No operating credit.*/
        attribute workLimitJ : Real = 0.035;
        attribute turnRateRadS : Real = 0.5;
    }
    part steerageStudy {
        doc /* Virtual direct-course study under yawStudy. Use installed GNSS antenna offset relative to the center of gravity with attitude and angular rate at capture, including buffered replay. Preserve independent observation ages, full innovation gates, drift checks and verified arrival. Compare antenna correction alone, minimum steering speed alone and together. Require the featherStudy steering speed through water on both wind forecasts, ramping from below the target over the horizon. Prefer jointly feasible plans and report deficits when recovery conflicts with yaw or drive authority. Repeat on unused phases before claiming a gain. No hardware or mission credit.*/
        attribute minimumMps : Real = featherStudy.steerageMps;
    }
    part progressStudy {
        doc /* Virtual comparison under steerageStudy. Allow extra time past the normal tack or jibe limit only with recent reduction in wrapped heading error and clear projected water. Recheck observations, traffic, chart and reserve during the turn. Never reset turn age. Measure time tracking the commanded heading with steering speed and bounded heel, eastward progress and drive energy per metre, sustained recovery after loss of control and safety events including intervention. Use the turn heading tolerance, steerageStudy minimum speed and a moderate heel band as diagnostic thresholds. Treat observation cutoff as censoring. Preserve verified arrivals separately. No hardware or mission credit.*/
        attribute normalS : Real = 18;
        attribute limitS : Real = 36;
        attribute windowS : Real = 4;
        attribute gainRad : Real = 0.08;
        attribute observeS : Real = 300;
        attribute headingRad : Real = 0.23;
        attribute heelRad : Real = 0.35;
        attribute holdS : Real = 1;
    }
    part assistStudy {
        doc /* Virtual fixed-wing turn assist under progressStudy. Forecast the remaining yaw authority of the rudder from signed through-water speed, projected immersion and shaft travel. When heading capture is threatened, use the forward wing to cover the predicted moment shortfall on tacks, jibes and course corrections. Preserve yaw work, steering speed, roll, energy, clearance, traffic and timeout protections. Compare against the progress pilot on matched forcing and repeat with unused phases. Measure sustained control, progress, recovery and safety. All gains and moment estimates are screening hypotheses only. No mission or hardware credit.*/
        attribute headingRad : Real = progressStudy.headingRad;
        attribute steeringGain : Real = 5.5;
        attribute assistWeight : Real = 1.5;
    }
    part flowStudy {
        doc /* Virtual follow-up under assistStudy. Predict weak rudder flow from the adverse stern phase, heading rotation and measured deceleration beyond the nominal thrust and drag forecast. Bound the slowdown residual by the stability profile uncertainty and decay it over the reach lead time. Suppress reversal-only requests in adequate flow. Repeat five boundary settings on two matched and two unused draws. Compare the same four measures and observed wing moment, without changing safety or admission. No hardware or launch credit.*/
        attribute flowLeadS : Real = reachStudy.leadS;
    }
    part momentStudy {
        doc /* Virtual matched comparison under flowStudy. At assisted turns branch from the same simulation state with the issued shaft targets held. Compare signed body yaw moments at predicted and achieved shaft angles and under subsequent updates. Include finite blade lift, local crossflow, wing pressure arm and shaft dynamics. Use installed geometry and sensed motion only in the pilot. Keep the same supervisor, work, power, steerage, progress and recording rules. Repeat the swell grid and reserve unused wave phases for comparison. No operating or hardware credit.*/
        attribute bladeSlope : Real = 4.4;
    }
}
