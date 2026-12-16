package BlueDogDockEvidence {
    private import BlueDogHABEvidence::Source;
    part zhang2018 : Source {
        attribute :>> citation = "Zhang Z, Lyu Y, Raza F, Qian H (2018). Design and Control of A Hybrid Sailboat for Enhanced Tacking Maneuver. IEEE WCICA, 377-382. DOI 10.1109/WCICA.2018.8630335.";
        attribute :>> url = "https://arxiv.org/abs/1811.11886";
        attribute :>> sourceKind = "Peer-reviewed conference paper; author manuscript abstract.";
        attribute :>> inspected = "Abstract inspected 2026-12-11; full experimental dataset not audited.";
        attribute :>> scope = "Propeller-assisted model-sailboat tacking experiments.";
        attribute :>> finding = "Reports improved tacking success and approximately 10 percent higher maneuver average speed despite added mass.";
        attribute :>> transferLimit = "Supports assistance as a candidate, not superiority in Gorge waves or multiweek endurance. No force coefficient is calibrated from this result.";
    }
    part roboat2023 : Source {
        attribute :>> citation = "Wang W et al. (2023). Roboat III: An autonomous surface vessel for urban transportation. Journal of Field Robotics 40, 1996-2009. DOI 10.1002/rob.22237.";
        attribute :>> url = "https://doi.org/10.1002/rob.22237";
        attribute :>> sourceKind = "Peer-reviewed surface-vessel implementation and experiments.";
        attribute :>> inspected = "Publisher abstract and electronics/latching passages inspected 2026-12-11; no charging-cycle endurance dataset audited.";
        attribute :>> scope = "Amsterdam waterways, autonomous docking and an integrated wireless charging interface.";
        attribute :>> finding = "Autonomous dock approach and mechanical attachment have field precedent; onboard charging hardware was integrated.";
        attribute :>> transferLimit = "Does not qualify Blue Dog capture envelopes, Gorge swell/current, unattended weeks or a particular charger efficiency.";
    }
}
