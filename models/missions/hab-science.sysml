package BlueDogHABScience {
    private import ScalarValues::*;
    doc /* Conceptual scientific system, not installed Blue Dog equipment. Remote
     * sensing means observation without water contact; a telemetered submerged
     * probe is in situ. HAB here primarily concerns freshwater cyanobacteria;
     * toxin-producing benthic mats need not form a visible surface bloom. */
    part questions {
        attribute occurrenceQuestion : String = "Where and when are toxin-producing organisms and measured cyanotoxins present, including low-pigment conditions?";
        attribute sources : String = "How do plankton, attached mats, detached particles and dissolved material contribute to downstream occurrence?";
        attribute drivers : String = "How do water conditions, nutrients and flow relate to changes, with production and transport distinguished?";
        attribute inference : String = "Under what local conditions can remotely observed optical signals predict a useful biological or chemical product?";
        attribute ecology : String = "What exposure and biological response observations are needed to connect occurrence to ecosystem effects?";
    }
    part ecosystem {
        part plankton;
        part attachedMats;
        part transportedParticles;
        part dissolvedMaterial;
        part waterAndSediment;
        part exposedBiota;
        doc /* Compartments to investigate, not an executable ecological dynamics model. No rates or causal effects have been estimated. */
    }
    part def Datum {
        attribute product : String;
        attribute acquisition : String;
        attribute limitation : String;
        attribute requiredContext : String;
    }
    part optical : Datum {
        attribute :>> product = "Reflectance, mapped surface bloom/pigment proxy, uncertainty and spatial support.";
        attribute :>> acquisition = "Remote observation plus retrieval algorithm; satellite or drone.";
        attribute :>> limitation = "Pigment and toxin risk are inferred; clouds, pixel mixing and optical penetration constrain coverage. No direct chemical identification.";
        attribute :>> requiredContext = "Sensor/bands, acquisition time, footprint, processing version, masks, optical water conditions and paired reference observations.";
    }
    part profiles : Datum {
        attribute :>> product = "Depth-resolved temperature, dissolved oxygen, pH, conductivity, turbidity and pigment fluorescence.";
        attribute :>> acquisition = "In-situ calibrated probes; fluorescence remains a biomass proxy.";
        attribute :>> limitation = "Remote surface temperature or turbidity estimates do not replace a depth profile; drift, fouling and matrix effects need checks.";
        attribute :>> requiredContext = "UTC time, coordinates, depth datum, response time, units, calibration checks and uncertainty.";
    }
    part chemistry : Datum {
        attribute :>> product = "Assay-specific cyanotoxins and nutrients; distinguish total, dissolved and particulate fractions.";
        attribute :>> acquisition = "Collected sample and validated assay; any proposed in-situ chemical analyzer needs equivalent validation.";
        attribute :>> limitation = "ELISA screening and congener-specific chemical analysis are different products. Optical correlations are not toxin concentrations.";
        attribute :>> requiredContext = "Sample volume/matrix, filtration and extraction, holding conditions, analyte/congener, method, units, detection/quantification limits, blank/replicate/recovery controls.";
    }
    part organisms : Datum {
        attribute :>> product = "Community identity/abundance and toxin-production genetic potential.";
        attribute :>> acquisition = "Collected material for microscopy and molecular assays such as qPCR.";
        attribute :>> limitation = "Gene abundance establishes potential, not expression or measured toxin; pigment cannot identify all taxa or toxic strains.";
        attribute :>> requiredContext = "Sample matrix/volume, preservation, taxonomic resolution, assay targets, controls and normalization.";
    }
    part benthic : Datum {
        attribute :>> product = "Attached-mat cover, normalized mat toxin/organism measurements and transported coarse-particle samples.";
        attribute :>> acquisition = "Shore or benthic field team and laboratory; imagery can document visible cover where conditions permit.";
        attribute :>> limitation = "Surface water grabs and overhead images alone do not characterize obscured bed material or its toxin content.";
        attribute :>> requiredContext = "Habitat, substrate, depth, sampled area/biomass, particle collection method and matching flow/time observations.";
    }
    part transport : Datum {
        attribute :>> product = "Time-aligned discharge/current, water level, meteorology and quantitative concentration observations.";
        attribute :>> acquisition = "Existing gauges and models, remote context where validated, plus local in-situ observations as needed.";
        attribute :>> limitation = "Concentration and velocity coverage must support any flux estimate; sparse occurrence and SPATT extract values do not establish a load.";
        attribute :>> requiredContext = "Reach and cross-section support, time/depth alignment, gauge provenance, uncertainty and travel-time assumptions.";
    }
    part effects : Datum {
        attribute :>> product = "Exposure and biological-response observations for a separately defined ecological endpoint.";
        attribute :>> acquisition = "Biological field/laboratory study linked to chemical and habitat observations.";
        attribute :>> limitation = "Toxin occurrence alone does not establish causal ecosystem harm; endpoint and confounders remain to be selected.";
        attribute :>> requiredContext = "Species/endpoint, exposure duration, controls, sampling design and relevant permissions; not allocated to the boat.";
    }
    item def SamplingPlan;
    item def OpticalScene;
    item def ContactRecord {
        attribute observationID : String;
        attribute specimenID : String;
        attribute utcTimeAndPosition : String;
        attribute depthAndDatum : String;
        attribute variableUnitsAndUncertainty : String;
        attribute calibrationAndQuality : String;
    }
    item def MaterialSample {
        attribute specimenID : String;
        attribute collectionRecordID : String;
        attribute matrixAndFraction : String;
        attribute amountAndUnits : String;
        attribute handlingAndCustody : String;
    }
    item def LaboratoryResult {
        attribute specimenID : String;
        attribute analyteAndMethod : String;
        attribute valueUnitsAndNormalization : String;
        attribute detectionLimitsAndCensoring : String;
        attribute controlsAndUncertainty : String;
        doc /* Logical information contract; strings document record fields, not a selected wire format or numerical assay implementation. */
    }
    item def CuratedDataset;
    part observingSystem {
        doc /* Candidate roles and typed exchanges. Flow declarations express intended transfers, not execution, deployed equipment or proven sample integrity. */
        part scienceUser { out item plan : SamplingPlan; in item dataset : CuratedDataset; }
        part remotePlatform { out item imagery : OpticalScene; }
        part mobilePlatform { in item plan : SamplingPlan; out item samples : MaterialSample; out item records : ContactRecord; }
        part fixedStation { out item records : ContactRecord; }
        part benthicTeam { in item plan : SamplingPlan; out item samples : MaterialSample; }
        part laboratory { in item water : MaterialSample; in item bedMaterial : MaterialSample; out item assays : LaboratoryResult; }
        part curator { in item imagery : OpticalScene; in item mobile : ContactRecord; in item fixed : ContactRecord; in item assays : LaboratoryResult; out item dataset : CuratedDataset; }
        flow mobilePlan from scienceUser.plan to mobilePlatform.plan;
        flow bedPlan from scienceUser.plan to benthicTeam.plan;
        flow waterSamples from mobilePlatform.samples to laboratory.water;
        flow bedSamples from benthicTeam.samples to laboratory.bedMaterial;
        flow sceneRecords from remotePlatform.imagery to curator.imagery;
        flow mobileRecords from mobilePlatform.records to curator.mobile;
        flow stationRecords from fixedStation.records to curator.fixed;
        flow assayRecords from laboratory.assays to curator.assays;
        flow scienceProduct from curator.dataset to scienceUser.dataset;
    }
    action defineStudy;
    action observeOptically;
    action collectWaterAndProfiles;
    action observeContinuously;
    action collectBedAndParticles;
    action assayMaterial;
    action reconcileAndPublish;
    allocation allocate defineStudy to observingSystem.scienceUser;
    allocation allocate observeOptically to observingSystem.remotePlatform;
    allocation allocate collectWaterAndProfiles to observingSystem.mobilePlatform;
    allocation allocate observeContinuously to observingSystem.fixedStation;
    allocation allocate collectBedAndParticles to observingSystem.benthicTeam;
    allocation allocate assayMaterial to observingSystem.laboratory;
    allocation allocate reconcileAndPublish to observingSystem.curator;
    dependency opticalProduct from observeOptically to optical;
    dependency profileProduct from collectWaterAndProfiles to profiles;
    dependency chemistryProduct from assayMaterial to chemistry;
    dependency identityProduct from assayMaterial to organisms;
    dependency bedProduct from collectBedAndParticles to benthic;
    dependency contextProduct from reconcileAndPublish to transport;
    dependency ecologyBoundary from questions to effects;
}
