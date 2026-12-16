package BlueDogMethaneEvidence {
    private import BlueDogHABEvidence::Source;
    part gentemann2020 : Source {
        attribute :>> citation = "Gentemann CL et al. (2020). Saildrone: Adaptively Sampling the Marine Environment. BAMS 101, E744-E762.";
        attribute :>> url = "https://doi.org/10.1175/BAMS-D-19-0015.1";
        attribute :>> sourceKind = "Peer-reviewed ocean observation campaign.";
        attribute :>> inspected = "University of Rhode Island repository abstract and indexed article passages, 2026-12-11; full publisher page unavailable.";
        attribute :>> scope = "Sixty-day coastal/ocean observing cruise; not a confined Columbia reach.";
        attribute :>> finding = "Long-duration sailing observations have field precedent.";
        attribute :>> transferLimit = "No transfer of stationkeeping accuracy, installed resources, river access or affordability to Blue Dog.";
    }
    part yin2026 : Source {
        attribute :>> citation = "Yin S et al. (2026). Phase-based station-keeping strategy for unmanned sailboats: Disturbance estimation and navigation mode switching. Ocean Engineering 359, 126031.";
        attribute :>> url = "https://doi.org/10.1016/j.oceaneng.2026.126031";
        attribute :>> sourceKind = "Peer-reviewed station-area control study.";
        attribute :>> inspected = "Indexed publisher abstract and sea-trial description, 2026-12-11; full paper not inspected.";
        attribute :>> scope = "2.5 m sailboat; two trials over 30 minutes within an 80 m radius.";
        attribute :>> finding = "Sailing can retain a bounded area in demonstrated conditions.";
        attribute :>> transferLimit = "Short area-retention trials do not establish precise point holding or multiweek river coverage. No numeric tolerance is adopted from this paper.";
    }
    part ballenger2026 : Source {
        attribute :>> citation = "Ballenger DE, Harrison JA (2026). Rates and controls of methane emission from four Pacific northwest reservoirs with contrasting management regimes. Limnology and Oceanography Letters 11, e70151.";
        attribute :>> url = "https://doi.org/10.1002/lol2.70151";
        attribute :>> sourceKind = "Peer-reviewed local reservoir field study.";
        attribute :>> inspected = "Main article methods, results and discussion, 2026-12-11. Supplement and archived data not audited; no independent reanalysis.";
        attribute :>> scope = "Bonneville, The Dalles, Detroit and Cougar; two years, approximately every two months; deep forebay stations.";
        attribute :>> finding = "Anchored-boat chambers recorded methane for 30-90 minutes per deployment. Bubble release contributed materially; seasonal and preceding-hour pressure associations motivate denser temporal and spatial coverage.";
        attribute :>> transferLimit = "Discrete forebay observations do not resolve individual events or whole-reservoir emissions. Association is not causation; chlorophyll is not a toxin measurement. No CO2 result or Blue Dog performance claim.";
    }
    part xiao2020 : Source {
        attribute :>> citation = "Xiao S et al. (2020). A Fast-Response Automated Gas Equilibrator (FaRAGE) for continuous in situ measurement of CH4 and CO2 dissolved in water. HESS 24, 3871-3880.";
        attribute :>> url = "https://doi.org/10.5194/hess-24-3871-2020";
        attribute :>> sourceKind = "Peer-reviewed instrument method.";
        attribute :>> inspected = "Abstract, introduction and method description, 2026-12-11.";
        attribute :>> scope = "Flow-through gas equilibration coupled to an analyzer; inland-water concentration mapping.";
        attribute :>> finding = "Continuous dissolved CH4/CO2 measurement is feasible; equilibration and analyzer response determine usable resolution.";
        attribute :>> transferLimit = "Published response and accuracy belong to the tested setup. Economical equilibrator does not establish affordable analyzer, installed power or autonomous endurance.";
    }
    part bastviken2020 : Source {
        attribute :>> citation = "Bastviken D et al. (2020). Technical note: Facilitating the use of low-cost methane (CH4) sensors in flux chambers - calibration, data processing, and an open-source make-it-yourself logger. Biogeosciences 17, 3659-3667.";
        attribute :>> url = "https://doi.org/10.5194/bg-17-3659-2020";
        attribute :>> sourceKind = "Peer-reviewed sensor calibration method.";
        attribute :>> inspected = "Abstract and methods sections 2.1-2.3, 2026-12-11.";
        attribute :>> scope = "Low-cost headspace methane sensors with temperature/humidity correction and reference calibration.";
        attribute :>> finding = "Calibrated relative methane changes can support chamber flux measurement; individual sensor response and environmental interference need treatment.";
        attribute :>> transferLimit = "A headspace sensor is not a dissolved-gas probe. Sensor affordability does not establish unattended chamber reliability or whole-campaign cost.";
    }
}
