package BlueDogWetLabs {
    private import ScalarValues::*;
    private import DocumentQueries::*;
    doc /* SC-01 alternatives for a single removable laboratory position.
     * A survey carries one configured lab. Catalogue entries are alternatives,
     * never a bill of materials. No module is selected for deployment. */

    item def Manifest {
        attribute manifestId : String;
        attribute labId : String;
        attribute moduleSerial : String;
        attribute interfaceRevision : String;
        attribute firmwareRevision : String;
        attribute calibrationSet : String;
        attribute channelMapId : String;
        attribute loadProfileId : String;
        doc /* Versioned references to the probe serials, product IDs, units,
         * ranges, calibrations and expiry, sample and settling rules, and
         * installed wet load and power test. VC1 checks the approved inventory
         * and update capability. Self-identification is not authorization. */
    }
    item def RunRequest {
        attribute campaignId : String;
        attribute windowId : String;
        attribute productId : String;
        attribute installation : Integer;
        attribute expiresUtc : String;
        doc /* VC1 issues a new positive installation number after replacement,
         * reset or disconnection. Never reuse a number within the campaign.
         * An expired or mismatched request cannot start sampling. */
    }
    port def Service {
        in item identity : Manifest;
        out item request : RunRequest;
    }
    interface def LabService {
        end boat : Service;
        end lab : ~Service;
        flow identify from lab.identity to boat.identity;
        flow schedule from boat.request to lab.request;
    }
    port def Feed {
        doc /* Protected supply and dedicated return. PD1 owns isolation,
         * inrush limiting and fault removal. No backfeed through data pins.
         * Voltage range, trip curve, connector and signaling remain open. */
    }
    part def Carrier {
        part seat;
        part boltedRetainer;
        part fairing : BlueDogFairing::Installation;
        part dryConnectorBay;
        part sealedFeedthrough;
        doc /* Workshop concept. Locate the lab against a repeatable hull
         * datum with a keyed adapter and accessible fasteners. Share the
         * mounting pattern, not a fixed external outline. Route a sealed pigtail via the fixed header to
         * a dry connection under a service cover. Prove header isolation
         * after disconnect. F1 retention and blank checks precede commissioning. A fixed feedthrough separates the sealed core.
         * Keep cable strain off contacts and water paths inside each lab.
         * Refit the cover and leak test after service. No hot or wet mating. */
    }
    part def WetLab {
        part foot;
        part controller;
        part wettedAssembly;
        part conformalFace;
        part sealedShoe;
        doc /* F1 places the optical head or intake in the removable port
         * surface. Larger electronics, pumps and sample storage can stay
         * on a separate removable dry tray. Assess the complete lab together.
         * Water stays outside the dry connector space. No connector or tube
         * through the ballast lid. Only a packaging trial for the first head. */
        port supply : ~Feed;
        port service : ~Service;
        port data : ~BlueDogScience::Recorder;
        attribute labId : String;
        attribute product : String;
        attribute method : String;
        attribute referenceNeed : String;
        doc /* Each lab owns its exposed optics, intake, flow path, cleaning
         * and consumables as applicable. Keep the sampling point clear of
         * bubbles and hull wake. Survey the offset and wet depth per fit.
         * Support interrupted firmware service per SC-011. */
    }
    part habA : WetLab {
        attribute :>> labId = "HAB-01A";
        attribute :>> product = "Near-surface pigment and turbidity maps";
        attribute :>> method = "Direct phycocyanin and chlorophyll fluorescence, turbidity, temperature and depth";
        attribute :>> referenceNeed = "Cross-check a fixed probe and discrete pigments. Toxin and species claims need separate assays.";
    }
    part habB : WetLab {
        attribute :>> labId = "HAB-01B";
        attribute :>> product = "Water chemistry along the pigment transect";
        attribute :>> method = "HAB-01A channels plus conductivity, dissolved oxygen and pH in one cassette";
        attribute :>> referenceNeed = "Check drift, flow sensitivity, compensation and probe settling against independent chemistry.";
    }
    part habC : WetLab {
        attribute :>> labId = "HAB-01C";
        attribute :>> product = "Satellite comparison observations";
        attribute :>> method = "HAB-01A channels plus colored dissolved organic matter fluorescence and underwater irradiance";
        attribute :>> referenceNeed = "Synchronize a surface light reference and satellite pass. Establish attenuation with depth and check shading.";
    }
    part methane : WetLab {
        attribute :>> labId = "GHG-01M";
        attribute :>> product = "Dissolved methane survey";
        attribute :>> method = "Membrane head, local circulation as needed, flow status, pressure, temperature and depth";
        attribute :>> referenceNeed = "Check range, oxygen effects and response against gas samples. Measure at stations until underway response is demonstrated.";
    }
    part carbon : WetLab {
        attribute :>> labId = "GHG-01C";
        attribute :>> product = "Water carbon dioxide partial pressure";
        attribute :>> method = "Dedicated equilibrator, CO2 analyzer, pressure, flow status, temperature and depth";
        attribute :>> referenceNeed = "Check standards and independent samples. Total carbon and emissions require separate methods.";
    }
    part sampler : WetLab {
        attribute :>> labId = "SMP-01";
        attribute :>> product = "Discrete water specimens for shore analysis";
        attribute :>> method = "Dedicated intake and indexed containers, collection depth, time, volume and preservation record";
        attribute :>> referenceNeed = "Check blanks, carryover, recovered volume, custody and holding limits. Use a method-specific container and assay.";
    }
    dependency pigments from habA to BlueDogHABScience::profiles;
    dependency chemistryContext from habB to habA;
    dependency opticalContext from habC to habA;
    dependency opticalMatch from habC to BlueDogHABScience::optical;
    dependency gasMap from methane to BlueDogMethaneScience::dissolvedMethane;
    dependency carbonMap from carbon to BlueDogMethaneScience::dissolvedCO2;
    dependency specimens from sampler to BlueDogHABScience::chemistry;

    action def Exchange {
        action closeWindowAndRecover;
        then action transferToWorkshop;
        then action isolateAndProveOff;
        then action removeCleanAndInspect;
        then action secureDryAndCheckSeal;
        then action identifyOnLimitedSupply;
        then action checkFitAndMethod;
        then action commissionNewInstallation;
        doc /* In the workshop, after retrieval, with motion inhibited.
         * Permit tools, replacement seals, controlled tightening, bench
         * fixtures, calibration and a full leak check. No field exchange
         * or changeover time target. SC-008 applies only to the battery.
         * Verify isolation before unmating. Withdraw the face
         * laterally on the port side. Check the empty cup and header for
         * leakage. Inspect hard points and restore all flush well covers.
         * A blank keeps acquisition disabled. Inspection includes decontamination and sample
         * custody. A failed check leaves acquisition disabled. Never power
         * a wet or open connector. Diagnostic power cannot start pumps. */
    }
    action exchange : Exchange;
    allocate exchange.closeWindowAndRecover to BlueDogScience::operations.retrievalTeam;
    allocate exchange.transferToWorkshop to BlueDogScience::operations.retrievalTeam;
    allocate exchange.isolateAndProveOff to BlueDogScience::operations.workshopTechnician;
    allocate exchange.removeCleanAndInspect to BlueDogScience::operations.workshopTechnician;
    allocate exchange.secureDryAndCheckSeal to BlueDogScience::operations.workshopTechnician;
    allocate exchange.identifyOnLimitedSupply to BlueDogScience::vessel.core.vc1;
    allocate exchange.checkFitAndMethod to BlueDogScience::operations.investigator;
    allocate exchange.commissionNewInstallation to BlueDogScience::operations.dutyOperator;

    calc def FitsTrial {
        in installedKg : Real;
        in activeW : Real;
        in activeHoursPerDay : Real;
        in otherWhPerDay : Real;
        return fits : Boolean = installedKg > 0 and installedKg <= BlueDogScienceBudget::inputs.instrumentKg
            and activeW > 0 and activeHoursPerDay > 0 and activeHoursPerDay <= 24 and otherWhPerDay >= 0
            and activeW * activeHoursPerDay + otherWhPerDay <= BlueDogScienceBudget::labAllowanceWhPerDay;
        doc /* Compare against the generic trial only. Include mount, cabling,
         * fouling and maximum retained liquid. Use pack-side watts and include
         * warmup, pumping, cleaning, conversion and standby exactly once.
         * An overrun calls for a fresh budget, not rejection of the science. */
    }
    calc def CanUnmate {
        in inWorkshop : Boolean;
        in recoveredAndDry : Boolean;
        in motionInhibited : Boolean;
        in labPowerIsolated : Boolean;
        in recordsAndSpecimensSecured : Boolean;
        return allowed : Boolean = inWorkshop and recoveredAndDry and motionInhibited
            and labPowerIsolated and recordsAndSpecimensSecured;
        doc /* Workshop service scope only. Loss of communications alone
         * cannot establish isolation. Use physical verification at the bench. */
    }
    calc def Commissionable {
        in retainedAndSealed : Boolean;
        in electricalChecks : Boolean;
        in loadAndRecoveryReviewed : Boolean;
        in approvedManifest : Boolean;
        in calibrationCurrent : Boolean;
        in methodReady : Boolean;
        return ready : Boolean = retainedAndSealed and electricalChecks and loadAndRecoveryReviewed
            and approvedManifest and calibrationCurrent and methodReady;
        doc /* All checks refer to the fitted serial and current campaign.
         * Unknown is false. Revoke on disconnect, restart or loss of checks.
         * Whole-boat operating authority is separate. */
    }
    calc def EligibleRecord {
        in commissioned : Boolean;
        in expectedInstallation : Integer;
        in reportedInstallation : Integer;
        in manifestAndRequestMatch : Boolean;
        in freshAndInOrder : Boolean;
        in methodValid : Boolean;
        return eligible : Boolean = commissioned and expectedInstallation > 0
            and reportedInstallation == expectedInstallation and manifestAndRequestMatch
            and freshAndInOrder and methodValid;
        doc /* Necessary for live traceability. Match module, instrument,
         * channel, firmware, calibration, product and requested window.
         * Quarantine late records with their original identity for shore
         * review. Never assign them to the replacement or erase a gap. */
    }
    calc def CreditLabWindow {
        in commissioned : Boolean;
        in expectedInstallation : Integer;
        in reportedInstallation : Integer;
        in manifestAndRequestMatch : Boolean;
        in freshAndInOrder : Boolean;
        in methodValid : Boolean;
        in scheduled : Boolean;
        in firstCredit : Boolean;
        in positionAndDepth : Boolean;
        in dwellAndTime : Boolean;
        in instrumentValid : Boolean;
        in traceable : Boolean;
        in matchedReference : Boolean;
        in qualityAccepted : Boolean;
        return credited : Boolean =
            EligibleRecord(commissioned, expectedInstallation, reportedInstallation,
                manifestAndRequestMatch, freshAndInOrder, methodValid)
            and BlueDogScience::AcceptWindow(scheduled, firstCredit, positionAndDepth,
                dwellAndTime, instrumentValid, traceable, matchedReference, qualityAccepted);
        doc /* Require eligible observations across all required channels.
         * The scheduler owns the durable per-product credit and sequence
         * history. This predicate does not itself persist or deduplicate. */
    }
    calc def Options :> Query {
        Project(source = Named(qualifiedName = ("BlueDogWetLabs::habA", "BlueDogWetLabs::habB",
            "BlueDogWetLabs::habC", "BlueDogWetLabs::methane", "BlueDogWetLabs::carbon",
            "BlueDogWetLabs::sampler")), columns = (
            Column(name = "Lab", path = "labId"),
            Column(name = "Product", path = "product"),
            Column(name = "Measurement", path = "method"),
            Column(name = "Reference and limits", path = "referenceNeed")))
    }
    part def Catalogue :> Document {
        attribute redefines title = "SC-01 candidate wet laboratories";
        part entries : Table { calc rows : Options; }
    }
}
