package BlueDogMethaneScience {
    private import ScalarValues::*;
    private import BlueDogHABScience::Datum;
    part questions {
        attribute spatial : String = "Where are persistent or intermittent dissolved-gas gradients, and which locations merit direct flux observations?";
        attribute temporal : String = "How do measured surface flux and bubble events vary with water level, pressure and season?";
        attribute integration : String = "Can repeated mobile transects add useful spatial information to fixed reference observations at lower full campaign cost?";
        attribute boundary : String = "Methane cycling is an adjacent ecology question. Neither dissolved methane nor chlorophyll establishes HAB toxicity or causal bloom effects.";
    }
    part dissolvedMethane : Datum {
        attribute :>> product = "Dissolved CH4 concentration (mol/m3), or explicitly identified pCH4 with conversion provenance.";
        attribute :>> acquisition = "Contact intake/equilibrator and calibrated gas analyzer, validated submerged probe, or collected water with reference analysis.";
        attribute :>> limitation = "No validated remote retrieval is established by this review. Concentration alone supplies neither surface flux nor bubble emission.";
        attribute :>> requiredContext = "UTC, position, intake depth, water temperature, pressure, salinity where relevant, flow, transport/response lag, calibration and uncertainty.";
    }
    part dissolvedCO2 : Datum {
        attribute :>> product = "Optional dissolved CO2 concentration or pCO2; distinguish from total dissolved inorganic carbon.";
        attribute :>> acquisition = "Validated contact gas measurement; paired channel only if useful to the selected scientific question.";
        attribute :>> limitation = "Separate calibration and conversion are needed; methane evidence does not establish a CO2 emission budget.";
        attribute :>> requiredContext = "Same time/depth/lag context as CH4, gas-specific calibration and temperature/pressure conversion; any carbonate inference needs its own chemistry.";
    }
    part diffusiveFlux : Datum {
        attribute :>> product = "Diffusive CH4 flux (mol/m2/s), with area, interval, uncertainty and method identity.";
        attribute :>> acquisition = "Validated chamber measurement/partition, or concentration gradient plus independently justified gas-transfer model and atmospheric reference.";
        attribute :>> limitation = "A modeled flux is distinct from chamber evidence; transfer uncertainty and chamber disturbance must remain visible.";
        attribute :>> requiredContext = "Surface area, headspace volume, temperature/pressure, clock, ambient reference, chamber leakage/disturbance checks and partition version.";
    }
    part bubbleFlux : Datum {
        attribute :>> product = "Ebullitive CH4 flux (bubble release), event times and observation support; explicit non-detections and gaps.";
        attribute :>> acquisition = "Validated bubble-sensitive chamber/collector method with sufficient event coverage; acoustic inference would require independent calibration.";
        attribute :>> limitation = "Dissolved concentration cannot substitute for this product. Partitioned chamber flux is an estimate with method uncertainty.";
        attribute :>> requiredContext = "Bubble/event method, chamber footprint and duration, temporal resolution, quality flags, concurrent level/pressure and replication.";
    }
    part eventContext : Datum {
        attribute :>> product = "Synchronized water level, hydrostatic/barometric pressure, weather, operations and water-column context.";
        attribute :>> acquisition = "Existing gauges/operations records plus local pressure and water-quality sensors; remote imagery can add surface context.";
        attribute :>> limitation = "Gauge representativeness and time alignment require checking; remote context does not measure dissolved gas or underwater bubbles.";
        attribute :>> requiredContext = "Station identity, datum, UTC/time uncertainty, depth/temperature/DO/chlorophyll provenance, missing intervals and release/version.";
    }
    item def GasRecord :> BlueDogHABScience::ContactRecord {
        attribute gasPhaseAndProduct : String;
        attribute intakeFlowAndResponse : String;
        attribute conversionAndReference : String;
    }
    item def FluxRecord :> BlueDogHABScience::ContactRecord {
        attribute pathwayAndMethod : String;
        attribute areaVolumeAndInterval : String;
        attribute rawSeriesAndPartitionVersion : String;
        attribute eventAndContextIDs : String;
    }
    part observingSystem {
        part mobileMapper { out item gases : GasRecord; }
        part chamberTeam { out item fluxes : FluxRecord; }
        part fixedStation { out item gases : GasRecord; out item fluxes : FluxRecord; }
        part referenceLaboratory { out item reference : BlueDogHABScience::LaboratoryResult; }
        part contextProvider { out item context : BlueDogHABScience::ContactRecord; }
        part curator {
            in item mobile : GasRecord; in item fixed : GasRecord;
            in item campaignFlux : FluxRecord; in item stationFlux : FluxRecord;
            in item reference : BlueDogHABScience::LaboratoryResult;
            in item context : BlueDogHABScience::ContactRecord;
        }
        flow mobileData from mobileMapper.gases to curator.mobile;
        flow fixedData from fixedStation.gases to curator.fixed;
        flow fieldFlux from chamberTeam.fluxes to curator.campaignFlux;
        flow continuousFlux from fixedStation.fluxes to curator.stationFlux;
        flow referenceData from referenceLaboratory.reference to curator.reference;
        flow contextData from contextProvider.context to curator.context;
        doc /* Candidate scientific responsibilities, not selected equipment. The fixed role has alternative gas and flux configurations; a gas-only station cannot produce a flux record. */
    }
    action mapTransects;
    action measureChambers;
    action monitorEvents;
    action validateReferences;
    action alignContext;
    action curateObservations;
    allocate mapTransects to observingSystem.mobileMapper;
    allocate measureChambers to observingSystem.chamberTeam;
    allocate monitorEvents to observingSystem.fixedStation;
    allocate validateReferences to observingSystem.referenceLaboratory;
    allocate alignContext to observingSystem.contextProvider;
    allocate curateObservations to observingSystem.curator;
    dependency habitatContext from questions to BlueDogHABScience::questions;
}
