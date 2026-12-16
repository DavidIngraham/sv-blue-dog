package BlueDogMethaneMonitoring {
    private import ScalarValues::*;
    private import BlueDogHABGaps::Gap;
    private import BlueDogHABGaps::Recommendation;
    doc /* Qualitative concept comparison under review20261211. Judgments are proposed engineering directions, not measured performance, hardware selection or new challenge rules. */
    part spatialCoverage : Gap {
        attribute :>> identifier = "CH4-G01";
        attribute :>> missingData = "Paired spatial concentration and flux observations across selected depth/depositional zones.";
        attribute :>> evidenceStatus = "Local paper identifies restricted spatial support; wider holdings unaudited.";
        attribute :>> consequence = "Forebay results and a dissolved-gas hotspot cannot establish reservoir-wide emissions.";
        attribute :>> closureEvidence = "Scientist-designed paired transects and replicated flux sites; quantify spatial support before extrapolation.";
    }
    part eventCoverage : Gap {
        attribute :>> identifier = "CH4-G02";
        attribute :>> missingData = "Concurrent event-resolved bubble/diffusive flux and water-level/pressure records with seasonal replication.";
        attribute :>> evidenceStatus = "Local paper explicitly calls for higher temporal resolution; no audit establishes absence of other local records.";
        attribute :>> consequence = "A race-day map cannot resolve flux responses to individual operations events.";
        attribute :>> closureEvidence = "Validated fixed or repeated flux observations spanning event and baseline windows, with timing uncertainty and missing intervals retained.";
    }
    part productValidity : Gap {
        attribute :>> identifier = "CH4-G03";
        attribute :>> missingData = "Local paired references, response corrections and uncertainty for the proposed low-cost gas/flux instrument.";
        attribute :>> evidenceStatus = "Method transfer and installation evidence missing for Blue Dog; literature demonstrates methods, not this payload.";
        attribute :>> consequence = "Lag can misplace hotspots; drift or chamber artifacts can resemble events. A gas sensor alone cannot establish flux.";
        attribute :>> closureEvidence = "Independent gas references and chamber comparisons; lag, leakage, disturbance, temperature/humidity, fouling and partition sensitivity tests.";
    }
    dependency g01paper from spatialCoverage to BlueDogMethaneEvidence::ballenger2026;
    dependency g01datum from spatialCoverage to BlueDogMethaneScience::dissolvedMethane;
    dependency g01flux from spatialCoverage to BlueDogMethaneScience::diffusiveFlux;
    dependency g02paper from eventCoverage to BlueDogMethaneEvidence::ballenger2026;
    dependency g02datum from eventCoverage to BlueDogMethaneScience::bubbleFlux;
    dependency g02context from eventCoverage to BlueDogMethaneScience::eventContext;
    dependency g03paper from productValidity to BlueDogMethaneEvidence::xiao2020;
    dependency g03chamber from productValidity to BlueDogMethaneEvidence::bastviken2020;
    dependency g03datum from productValidity to BlueDogMethaneScience::dissolvedMethane;

    part def Concept {
        attribute conceptName : String;
        attribute output : String;
        attribute coverage : String;
        attribute limitation : String;
        attribute resources : String;
        attribute boatFit : String;
        attribute validation : String;
        attribute evidenceState : String default "Literature-supported method, prospective local implementation; costs and installed performance unknown.";
    }
    part dissolvedMapper : Concept {
        attribute :>> conceptName = "Mobile dissolved-gas mapping";
        attribute :>> output = "CH4 concentration; optional independently calibrated CO2; paired water-quality/context records.";
        attribute :>> coverage = "Repeated spatial transects and station intercomparisons; candidate way to locate gradients and choose flux sites.";
        attribute :>> limitation = "No direct bubble flux; diffusion requires additional transfer evidence. Moving survey confounds space/time without fixed references.";
        attribute :>> resources = "Analyzer/equilibrator, pump/intake, standards, energy, waterproofing and maintenance; full mass/power/cost unknown.";
        attribute :>> boatFit = "Strongest candidate mobile role. Compare sail, electric USV and conventional boat on the same data task; sailing event access and wind bias remain unmeasured.";
        attribute :>> validation = "Independent reference samples, step response and reverse transects at different speeds; logged intake depth/flow, fouling and geolocation lag.";
    }
    part floatingChambers : Concept {
        attribute :>> conceptName = "Replicated floating-chamber campaigns";
        attribute :>> output = "Local surface flux time series with validated diffusive/bubble partition and uncertainty.";
        attribute :>> coverage = "Direct comparison at selected stations; replication covers heterogeneity within a campaign.";
        attribute :>> limitation = "Limited area/time support; leaks, altered turbulence, motion and partitioning can bias estimates. Towing is a different unvalidated method.";
        attribute :>> resources = "Chambers/sensors, reference calibration, safe deployment/recovery, dwell time and operator effort; unattended vent/reset mechanism would need development.";
        attribute :>> boatFit = "Crewed reference baseline first. Blue Dog deployment/retrieval or stationkeeping is a separate speculative capability, not established by sailing a transect.";
        attribute :>> validation = "Paired reference chamber runs, replicates, leakage and motion controls, raw headspace records, independent partition assessment and recovery trials.";
    }
    part fixedSensors : Concept {
        attribute :>> conceptName = "Fixed observing stations";
        attribute :>> output = "Gas-only variant: concentration time series. Flux variant: validated cycling chamber/collector plus pressure/context; these variants are not equivalent.";
        attribute :>> coverage = "Best candidate for continuous event timing and seasonal persistence at selected locations; spatial representativeness requires multiple sites or mobile support.";
        attribute :>> limitation = "Concentration-only sensors cannot close the event-flux gap; a single station cannot represent a reservoir. Outages/drift and installation bias matter.";
        attribute :>> resources = "Mooring/access, power, telemetry/logging, protection, calibration and servicing; flux variant adds chamber reset and mechanical reliability.";
        attribute :>> boatFit = "Scientific temporal reference and viable fixed-only alternative. Blue Dog may map around or service stations only after value and handling feasibility are demonstrated.";
        attribute :>> validation = "Event/reference co-deployment, clock/pressure checks, drift and data completeness over service intervals, unattended reset and loss/recovery tests.";
    }
    dependency mapperEvidence from dissolvedMapper to BlueDogMethaneEvidence::xiao2020;
    dependency mapperProduct from dissolvedMapper to BlueDogMethaneScience::dissolvedMethane;
    dependency mapperGap from dissolvedMapper to spatialCoverage;
    dependency mapperAction from dissolvedMapper to BlueDogMethaneScience::mapTransects;
    dependency chamberEvidence from floatingChambers to BlueDogMethaneEvidence::ballenger2026;
    dependency chamberCalibration from floatingChambers to BlueDogMethaneEvidence::bastviken2020;
    dependency chamberProduct from floatingChambers to BlueDogMethaneScience::bubbleFlux;
    dependency chamberDiffusion from floatingChambers to BlueDogMethaneScience::diffusiveFlux;
    dependency chamberGap from floatingChambers to productValidity;
    dependency chamberAction from floatingChambers to BlueDogMethaneScience::measureChambers;
    dependency fixedEvidence from fixedSensors to BlueDogMethaneEvidence::ballenger2026;
    dependency fixedMethod from fixedSensors to BlueDogMethaneEvidence::bastviken2020;
    dependency fixedProduct from fixedSensors to BlueDogMethaneScience::eventContext;
    dependency fixedGap from fixedSensors to eventCoverage;
    dependency fixedAction from fixedSensors to BlueDogMethaneScience::monitorEvents;

    part pairedPilot : Recommendation {
        attribute :>> proposal = "Pilot repeated dissolved-gas transects around independent fixed flux/context references; retain conventional chamber work as the reference comparator.";
        attribute :>> priority = "First methane experiment after archive audit and data-user agreement; no automatic preference over the HAB pilot.";
        attribute :>> rationale = "Mobile coverage may add spatial context while fixed flux observations address event timing. If event flux alone is the user's priority, fixed stations may contribute more than Blue Dog.";
        attribute :>> nextEvidence = "Researchers identify useful sites/windows/products; audit archived data; compare incremental accepted spatial information against fixed-only and crewed/electric collection at full campaign cost.";
    }
    part scienceDemonstration : Recommendation {
        attribute :>> proposal = "Propose a complementary, initially propulsion-neutral science trial with separate concentration and flux products; retain the sailing challenge's existing qualification.";
        attribute :>> priority = "Proposed challenge direction, following paired pilot evidence.";
        attribute :>> rationale = "Reward independently validated records, repeat spatial/event coverage, uncertainty and cost per accepted product; passage speed cannot substitute for science quality. Compare cost only within equivalent products and support.";
        attribute :>> nextEvidence = "Set product-specific quality criteria with data users, then publish shared protocol; measure failed/missing records, full staff/campaign costs and achieved coverage before choosing scores or mandatory rules.";
    }
    part instrumentQualification : Recommendation {
        attribute :>> proposal = "Qualify concentration and flux payloads separately before allocating vessel resources or claiming autonomous methane capability.";
        attribute :>> priority = "Bench/reference work before installation; field qualification before scientific acceptance.";
        attribute :>> rationale = "Low sensor price does not establish low accepted-data cost. Chamber deployment and concentration mapping impose different mechanical and calibration demands.";
        attribute :>> nextEvidence = "Measure total mass, peak/continuous power, drag, storage, maintenance and recovery effects; identify a payload configuration and compare its paired references under missing data, drift, waves and event timing.";
    }
    dependency pilotSpatial from pairedPilot to spatialCoverage;
    dependency pilotTemporal from pairedPilot to eventCoverage;
    dependency pilotAction from pairedPilot to BlueDogMethaneScience::mapTransects;
    dependency trialGap from scienceDemonstration to eventCoverage;
    dependency trialAction from scienceDemonstration to BlueDogMethaneScience::curateObservations;
    dependency qualificationGap from instrumentQualification to productValidity;
    dependency qualificationAction from instrumentQualification to BlueDogMethaneScience::validateReferences;
    dependency configured from pairedPilot to BlueDogMethaneStudy::review20261211;
    dependency goalContribution from pairedPilot to BlueDogGoals::environmentalSampling;
    dependency challengeContext from scienceDemonstration to GorgeChallenge::transGorgeChallenge;
}
