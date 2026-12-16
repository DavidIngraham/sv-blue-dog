package BlueDogWaveMonitoringEvidence {
    private import BlueDogHABEvidence::Source;
    part akiyama2023 : Source {
        attribute :>> citation = "Akiyama T, Roncin K, Bousquet JF (2023). A Hardware-in-the-Loop Simulator to Optimize Autonomous Sailboat Performance in Real Ocean Conditions. JMSE 11(6),1104. DOI 10.3390/jmse11061104.";
        attribute :>> url = "https://www.mdpi.com/2077-1312/11/6/1104";
        attribute :>> sourceKind = "Peer-reviewed journal paper, open full text.";
        attribute :>> inspected = "Sections 2.1 and 2.2 inspected 2026-12-11.";
        attribute :>> scope = "Six-DOF sailboat simulator using hydrodynamic measurements and computed unsteady coefficients; different vessel.";
        attribute :>> finding = "Wave response requires added mass and damping; sail and underwater lifting surfaces affect dynamics. Supports coupled environmental/control tests.";
        attribute :>> transferLimit = "Does not supply monitoring-craft coefficients, validate the reduced response family or prove motor-sailing superiority.";
    }
    part augier2012 : Source {
        attribute :>> citation = "Augier B, Bot P, Hauville F, Durand M (2012). Experimental validation of unsteady models for fluid structure interaction: Application to yacht sails and rigs. J Wind Eng Ind Aerodyn 101,53-66. DOI 10.1016/j.jweia.2011.11.006.";
        attribute :>> url = "https://doi.org/10.1016/j.jweia.2011.11.006";
        attribute :>> sourceKind = "Peer-reviewed journal experiment; abstract and indexed manuscript passages.";
        attribute :>> inspected = "Abstract and full-scale instrumentation passages inspected 2026-12-11; publisher full text inaccessible.";
        attribute :>> scope = "Full-scale soft-sail yacht in moderate head swell.";
        attribute :>> finding = "Simultaneous attitude, apparent-wind and rig-load measurements expose unsteady aeroelastic effects.";
        attribute :>> transferLimit = "Motivates synchronized physical testing; no coefficients transferred to a small rigid-wing monitoring craft.";
    }
    part huijgens2023 : Source {
        attribute :>> citation = "Huijgens LJG, Vrijdag A, Hopman JJ (online 2022; volume 2023). Hardware in the loop experiments on the interaction between a diesel-mechanical propulsion system and a ventilating propeller. J Marine Engineering and Technology 22(4),199-211. DOI 10.1080/20464177.2022.2138736.";
        attribute :>> url = "https://doi.org/10.1080/20464177.2022.2138736";
        attribute :>> sourceKind = "Peer-reviewed journal experiment; institutional published manuscript.";
        attribute :>> inspected = "Institutional abstract, setup and conclusion passages inspected 2026-12-11.";
        attribute :>> scope = "Open-water propeller/prime-mover interaction with imposed ventilation.";
        attribute :>> finding = "Ventilation can cause coupled thrust and machinery transients that a static wet-area multiplier does not capture.";
        attribute :>> transferLimit = "No electric small-craft thrust-loss curve transferred. Wet-disk retention in the study is explicitly a sensitivity surrogate.";
    }
    dependency responseBasis from BlueDogWaveMonitoringConfiguration::study to akiyama2023;
    dependency apparentWindEvidence from BlueDogWaveMonitoringVerification::physicalComparison to augier2012;
    dependency ventilationEvidence from BlueDogWaveMonitoringVerification::physicalComparison to huijgens2023;
}
