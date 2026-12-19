package BlueDogScienceHull {
    private import ScalarValues::*;
    part def Parent {
        doc /* H1 is an SC-01 sail study, in metres, kilograms and seconds.
         * Origin at mid-length on construction plane, x forward, y port, z up.
         * Depth to keel shoulder. Span below shoulder. Sweep from vertical
         * between shoulder and toe, with a straight aft edge. Surface is
         * finished outside glass. Round plan sections converge on a flat sole.
         * Dry bench access from the deck with a separate F1 port-side wet head.
         * No approved offsets, laminate, speed, stability or fit evidence. */
        attribute length : Real = 1.32;
        attribute beam : Real = 0.38;
        attribute deck : Real = 0.125;
        attribute depth : Real = 0.105;
        attribute span : Real = 0.36;
        attribute aft : Real = -0.255;
        attribute rootChord : Real = 0.535;
        attribute rootWidth : Real = 0.118;
        attribute toeWidth : Real = 0.068;
        attribute sweepDeg : Real = 36;
        doc /* The central bay is a gross packaging envelope.
         * Below the C1 tray floor it includes the fixed F1 wet pocket.
         * The combined mass datum assumes transverse balance. The wet head exits to port via F1.
         * Reweigh each assembly, including its transverse offset. */
        attribute labX : Real = -0.055;
        attribute labBottom : Real = -0.165;
        attribute labLength : Real = 0.155;
        attribute labWidth : Real = 0.064;
        attribute clearance : Real = 0.006;
        attribute waterDensity : Real = 1000;
        attribute ballastDensity : Real = 7800;
        attribute ballastKg : Real = 8;
        attribute ballastHeight : Real = 0.095;
        attribute skinKgM2 : Real = 2.4;
        attribute structureKg : Real = BlueDogChassis::allowance.installedKg;
        attribute rigKg : Real = 1.25;
        attribute rigZ : Real = 0.65;
        attribute labZ : Real = -0.065;
        attribute machineryZ : Real = 0.015;
        attribute machineryTravel : Real = 0.35;
        attribute sail : Real = 0.40;
        attribute aspect : Real = 3.6;
        attribute mast : Real = 0.105;
        attribute rudder : Real = 0.022;
        attribute rudderSpan : Real = 0.20;
        attribute arm : Real = 0.52;
        attribute beamStep : Real = 0.025;
        attribute spanStep : Real = 0.04;
        attribute sweepStepDeg : Real = 4;
        doc /* Screening allowances. Total includes the SC-01 sail subtotal once.
         * Installed lab is separated from the rest of that subtotal. Trim by
         * solving the required centroid of the remaining equipment. C1 resolves
         * the two drives at their axes and other structure at midships.
         * Uniform skin includes deck, PET-G and glass. Dense ballast occupies a
         * fraction of the lower keel. Use the three steps for a local grid.
         * Rudder and wing are trial force surfaces, outside the loft. */
    }
    part study {
        ref part parent = BlueDogScience::vessel.hull;
        attribute equipmentKg : Real = BlueDogScienceBudget::sail.subtotalKg - labKg;
        attribute labKg : Real = BlueDogScienceBudget::inputs.instrumentKg;
        attribute usableWh : Real = BlueDogScienceBudget::sail.usableWh;
        attribute reserveWh : Real = usableWh - BlueDogScienceBudget::sail.deployableWh;
        attribute averageW : Real = BlueDogScienceBudget::sail.dailyWh / 24;
    }
    dependency loading from study to BlueDogScienceBudget::sail;
    part steeringTrial {
        doc /* SC-01 H1 sensitivity only. Fit the transverse economy pilot
         * to the parent foil at midchord with the sailing simulator's
         * thin-plate pressure arm. Borrow BlueDogDriveEnergy Inputs motor
         * constants and BlueDogUpwind Power hinge, friction and speed
         * threshold as explicit surrogates. Charge active holding and
         * braking on both axes. Disabled angles frozen by the simulation.
         * Driver input per enabled axis from the common 2804 component
         * screen, splitting shared feed overhead equally at nominal pack voltage. No installed motor,
         * mechanical fit, service interval or science credit inferred. */
        attribute allocationW : Real = BlueDogScienceBudget::inputs.actuatorW;
        attribute driverW : Real = BlueDogScienceBudget::nominalFeed.pairW / 2;
        attribute highBiasW : Real = (BlueDogScienceBudget::nominalFeed.feedMW
            + 2 * BlueDogScienceBudget::nominalFeed.higherMW) / 2000;
        attribute pressureScale : Real = 1;
        attribute pivot : Real = 0.5;
        attribute wingLocked : Boolean = false;
    }
    dependency trialLoading from steeringTrial to study;
    part coupledTrial {
        doc /* H1 development sensitivity. Re-solve the trial105 crescent
         * section on the parent planform. Borrow the 35 ms V2 worm bench
         * drive for both axes, retaining its inner controller gains and
         * testing the provisional rudder torque ceiling. For a first
         * inertia estimate treat the rig allowance and a 150 g portion
         * of the steering allowance as uniform midchord plates. No added
         * hardware mass or fit claim. Compare sectional appendage immersion
         * and local wave velocity against single-point loads. */
        attribute rudderPlateKg : Real = 0.15;
        attribute rudderRatingNm : Real = 0.75;
        attribute wingInertiaKgM2 : Real = study.parent.rigKg * study.parent.sail / study.parent.aspect / 12;
        attribute rudderChordM : Real = study.parent.rudder / study.parent.rudderSpan;
        attribute rudderInertiaKgM2 : Real = rudderPlateKg * rudderChordM * rudderChordM / 12;
        attribute spanStrips : Integer = 4;
    }
    dependency coupledLoading from coupledTrial to steeringTrial;
    part surveyTrial {
        doc /* H1 controller and aerodynamic sensitivities. Use the coupled
         * installation. Aim below the synthetic instantaneous tilt screen.
         * A settled opportunity additionally needs uninterrupted prior
         * time within the sampling envelope. Neither earns science credit.
         * The extra aerodynamic grid probes spanwise flow and low speed.
         * Preserve the original attached-flow applicability limits. */
        attribute heelTargetRad : Real = 0.10;
        attribute settleS : Real = 1;
        attribute minProgressMps : Real = 0.35;
        attribute headingOffsetRad : Real = 0.14;
        attribute unloadRad : Real = 0.28;
        attribute lowSpeedMps : Real = 1.8;
        attribute spanFlowDeg : Real = 30;
        attribute alphaStartDeg : Real = -20;
        attribute alphaEndDeg : Real = 24;
        attribute alphaStepDeg : Real = 4;
    }
    dependency surveyLoading from surveyTrial to coupledTrial;
    part passageTrial {
        doc /* SC-006 synthetic H1 pass and reciprocal return. Use the
         * longest course timeout for a 55 m return. The trial pack
         * envelope rounds up two 12 V drives at full current plus
         * retained loads. Neither headway nor a safe site is established.
         * The low-energy challenge matches the river reserve fixture. */
        attribute beatEaseRad : Real = 0.245;
        doc /* Endpoint trim is an H1 controller sensitivity. Require
         * every independent reciprocal forecast to finish. For this
         * screen derate the slowest ground progress by ten percent.
         * This is not a measured lower confidence bound. */
        attribute endpointEaseRad : Real = 0.255;
        attribute forecastCount : Integer = 4;
        attribute progressFactor : Real = 0.90;
        attribute challengeCurrentMps : Real = 1.0;
        attribute planningPackW : Real = 80;
        attribute homeLimitS : Integer = 360;
        attribute lowMarginWh : Real = 0.035;
        attribute assumedReady : Boolean = true;
    }
    dependency passageLoading from passageTrial to surveyTrial;
    part prebuildTrial {
        doc /* SC-006 H1 sensitivity probes. Use new weather draws.
         * Scale aerodynamic force and moment together. Apply unexpected
         * opposing current after the home decision. These are trial
         * perturbations, not measured tolerances or operating limits. */
        attribute draws : Integer = 12;
        attribute wingFraction : Real = 0.20;
        attribute currentErrorMps : Real = 0.15;
        attribute largerErrorMps : Real = 0.30;
    }
    dependency prebuildLoading from prebuildTrial to passageTrial;
}
