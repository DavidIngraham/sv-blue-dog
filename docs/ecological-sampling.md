# Which ecological measurements should Blue Dog deliver?

**OOSEM:** Mission needs · Scientific system architecture · Analysis and validation · [Current assessment](current-assessment.md)

I want to make affordable measurements that help explain the Columbia River ecosystem. The active mission is **persistent river monitoring for weeks**: remain within an observation area or repeat transects through changing conditions. Harmful algal blooms and reservoir methane pose a common engineering question: **what useful observations can the platform deliver throughout that deployment?** Paired water sampling and repeated dissolved-gas mapping remain candidate tasks. Sailing, powered movement and fixed stations must earn their place through coverage, reference measurements and full campaign cost.

The [SysML study configuration](../models/configurations/hab-study.sysml) bounds this conclusion. It combines seven peer-reviewed sources with a small inventory of existing datasets, reviewed on 10 December 2026. It is a targeted research synthesis, not an exhaustive inventory of the Columbia basin. The [source register](../models/evidence/hab-literature.sysml) records what was inspected, geographic applicability and transfer limits. Regional evidence and studies from other water bodies motivate hypotheses to test locally.

The [methane extension](../models/configurations/methane-study.sysml), dated 11 December 2026, adds three peer-reviewed sources and a qualitative comparison of dissolved-gas mapping, floating chambers and fixed stations. It preserves the earlier HAB review and its dataset findings. Neither study establishes that an autonomous sailboat is the most economical way to obtain the missing observations.

## Start with the scientific question

For this first study, harmful algal blooms primarily means freshwater cyanobacteria and their toxins. The scientific context includes organisms suspended in the water, mats attached to the riverbed, detached particles and dissolved material. A visible surface bloom is only one condition of interest. Benthic means attached to, or associated with, the bed.

The [science model](../models/missions/hab-science.sysml) asks about occurrence, sources, transport, environmental drivers and the validity of optical inference. An ecological-effects study would also need a defined biological endpoint and exposure observations; finding a toxin is not sufficient to establish a causal effect on the ecosystem.

In Oregon river and reservoir systems, [Carpenter et al. (2025)](https://doi.org/10.3390/phycology5020016) identify unresolved quantitative questions about toxin production, release and transport. [Genzoli et al. (2024)](https://doi.org/10.1086/731975) show why mat and transported-particle observations matter in the Klamath watershed. The Klamath is a regional analog outside the Columbia basin; its findings do not establish Gorge concentrations or prevalence.

## Remote observations and contact measurements serve different purposes

Remote imagery can map optical signals and estimate bloom indicators. Its coverage and accuracy depend on the sensor, waterbody and retrieval method, as reviewed by [Wu et al. (2025)](https://doi.org/10.3390/rs17050918). A submerged sensor transmitting readings over a radio is still an **in-situ** instrument: it measures at the water, even though the operator is remote.

The important distinction is between observing a signal and inferring a chemical quantity. [Stumpf et al. (2016)](https://doi.org/10.1016/j.hal.2016.01.005) explain the variable relationship between pigments and toxins. More recently, [Karunakaran et al. (2026)](https://doi.org/10.1029/2026GL122098) used paired field measurements and PACE satellite observations to classify elevated microcystin risk in western Lake Erie. That result supports complementary optical and sample-based observation. It does not establish direct optical detection of the toxin or a validated Gorge classifier.

```sysml-report BlueDogHABDocuments::Measurements
```

The sample-based products distinguish toxin chemistry, organism identity and genetic potential. A toxin-production gene is not a measured toxin concentration. Laboratory methods also have different analyte coverage. The intended analyte, sample matrix and reporting units must be selected with the data user and laboratory before specifying the sampling hardware.

## Model the whole observation system

The boat is one contributor to a scientific system. A science user defines a sampling plan. Remote platforms supply imagery; fixed stations supply time series; the mobile platform collects water and profiles; a separate field team investigates bed material. A laboratory assays samples, and data curation joins the records using specimen identity, location, depth and time.

```sysml-view HABScienceArticle::observationSystem direction=LR
package HABScienceArticle {
    private import StandardViewDefinitions::*;
    view observationSystem : InterconnectionView {
        attribute depth = 1;
        expose BlueDogHABScience::observingSystem;
    }
}
```

The [workshop-swappable lab options](results.md#which-wet-lab-goes-on-the-boat) give the boat several ways to contribute. A mapping instrument returns readings. A sampler returns a specimen with a collection record. Its chemical result arrives later from the receiving laboratory. The intake, containers, preservation system, depth mechanism and analyzers still need selection. A useful comparison includes shore work and laboratory costs.

For the first optical study I would ask how well a fixed station represents the surrounding reach. The [USGS Kennewick inventory](https://waterdata.usgs.gov/nwis/uv?legacy=1&site_no=12514450) includes both fluorescence channels, temperature and turbidity. The [Willow Creek Reservoir study](https://www.usgs.gov/publications/temporal-and-spatial-monitoring-cyanobacterial-blooms-willow-creek-reservoir-north) shows how boat transects can reveal spatial variation alongside fixed monitoring. For a Columbia pilot I still need a contemporary reference, a shared depth and sensor comparisons over the expected range. A historical series alone cannot validate a new observation.

## Which data pieces are missing?

The gap register separates limitations demonstrated in a cited study from local coverage that has not yet been established. Depth-dependent optical interpretation is supported by [Kwon et al. (2020)](https://doi.org/10.1016/j.rse.2019.111517); the sampling depths from that reservoir study are not a Gorge requirement. [Rome et al. (2021)](https://doi.org/10.1016/j.scitotenv.2021.144984) provide a river example of why sparse samples can miss bloom timing. Local variability must determine useful depth spacing and revisit intervals.

```sysml-report BlueDogHABDocuments::Gaps
```

There is also a concrete, bounded dataset finding. In the downloaded [USGS 2022–2024 release](https://doi.org/10.5066/P1WVUCGF), site **453321122201100**, named “Columbia River W of Reed Island nr Washougal,” has a 20 September 2024 net-tow taxonomy row. The supplied site table flags taxonomy only, and the other supplied measurement tables contain no row with that site identifier. Within this release, that observation therefore lacks a matching toxin measurement. Other holdings may contain one. The station name and supplied longitude also need reconciliation before using the record in a geographic coverage calculation.

The original tables and their hashes are retained in the [source snapshot](../evidence/research/hab/2026-12-10/P1WVUCGF/manifest.json). The [reproducible inspection](../reviews/hab_data_gaps/README.md) identifies the exact tables and selection. It does not turn missing assays into zeros or interpret taxonomy entries as toxin evidence.

Existing work also includes the [USGS Tri-Cities program](https://www.usgs.gov/centers/washington-water-science-center/science/columbia-river-tri-cities-habs-study), which combines field and remote observations upstream, and the [Oregon 2016–2020 extract dataset](https://doi.org/10.5066/P96VPGH7). The latter's catalog was inspected, but table retrieval failed during this review. Neither catalog search nor an upstream monitoring program establishes complete Gorge coverage. Agency, tribal, utility and other research holdings still need a site/time/depth/matrix audit with the intended data users.

## Methane: choose the measurement before the platform

[Ballenger and Harrison (2026)](https://doi.org/10.1002/lol2.70151) provide a local reason to investigate methane, including Bonneville and The Dalles. Their deep-forebay chamber observations leave spatial and event-scale questions open. I interpret that as a reason to compare complementary observing methods. It does not establish demand for a sailboat or connect methane measurements directly to HAB toxicity.

The [methane science model](../models/missions/methane-science.sysml) distinguishes dissolved concentration, diffusive surface flux and **ebullition**, methane escaping as bubbles. Concentration maps describe gas in water. Flux describes gas crossing a surface per unit area and time. Converting one to the other requires additional measurements and a justified method; a dissolved-gas map alone cannot account for bubble emissions.

```sysml-report BlueDogMethaneDocuments::Measurements
```

[Xiao et al. (2020)](https://doi.org/10.5194/hess-24-3871-2020) demonstrate a continuous gas-equilibration method for CH4 and CO2. [Bastviken et al. (2020)](https://doi.org/10.5194/bg-17-3659-2020) support a different affordability route: calibrated headspace methane sensors in chambers. Neither paper establishes the price or endurance of an integrated Blue Dog payload. CO2 remains an optional, separately validated product; it should enter a pilot only when it answers the selected question.

```sysml-report BlueDogMethaneDocuments::Gaps
```

The [comparison model](../models/analyses/methane-monitoring.sysml) uses the same proposed spatial transects, event windows and seasonal repeats for all approaches. A floating chamber is a measurement method; a fixed station is a deployment arrangement. A fixed chamber can therefore combine both. The comparison distinguishes fixed concentration sensors from fixed flux instruments so that a cheaper sensor does not appear to deliver a different scientific product.

```sysml-report BlueDogMethaneDocuments::Comparison
```

My engineering judgment is that **fixed flux observations have the strongest fit to the event-timing question; Blue Dog's clearest prospective contribution is spatial mapping around those references**. A mobile craft could revisit gradients and help select where flux measurements would be useful. Deploying or servicing chambers is a separate mechanical capability to investigate, with little supporting Blue Dog evidence today.

```sysml-report BlueDogMethaneDocuments::Feasibility
```

The first methane experiment should compare paired mobile transects with a fixed-only baseline and conventional crewed collection, including an electric surface craft where available. A common reference site helps distinguish changing water from changing location. Test intake lag at different speeds and directions, calibration drift, wave effects, missing records and access during the desired event windows. Sailing's dependence on wind could bias when observations are possible; this is an engineering concern to measure, not a result of the methane paper.

There is no numerical winner yet. If fixed stations answer the user's question at lower cost, Blue Dog may contribute little to that study. If repeated spatial coverage is valuable and crewed visits dominate its cost, autonomous mapping becomes a credible application. The [published archive](https://doi.org/10.5281/zenodo.17179085) and other local holdings still need an audit; this extension has not downloaded or reanalyzed the methane data.

## Persist in a reach for weeks

The [persistent-monitoring mission](../models/missions/persistent-monitoring.sysml) changes the central engineering question. Repeated measurements need useful coverage through calms, changing current, darkness, cloud and interruptions. Deployment duration, measurement opportunity and quality-accepted data are separate outcomes.

There is relevant precedent, with limits. [Gentemann et al. (2020)](https://doi.org/10.1175/BAMS-D-19-0015.1) describe a 60-day ocean observing cruise. [Yin et al. (2026)](https://doi.org/10.1016/j.oceaneng.2026.126031) report short sailboat station-area trials. Neither establishes multiweek river performance for Blue Dog. Holding an area, holding a precise point and sampling a moving transect need different tolerances.

The comparison includes sailing, powered and mixed modes. I count only the time when the boat can observe the requested water with the instrument ready.

The [configured comparison](../models/configurations/persistent-monitoring.sysml) uses two- and four-week horizons and both station-area and repeat-transect tasks. All four concepts share the same declared conceptual battery, payload, solar allowance and environmental history. Sail-only means wind propulsion with solar-powered instruments. Hybrid uses sailing or bounded motor assistance. Solar-electric uses the motor for movement and current compensation. The fixed moored concept supplies station observations and receives no transect credit; moving a mooring would require a separately modeled service operation.

The [monitoring simulator](mission-simulation.md#persistent-observation-execution) reuses the sailing simulator's weather generator, sailing-performance interpolation, route-current convention and native energy equations. Its initial reach and power allowances are synthetic. The [study guide](simulation-studies.md#persistent-river-monitoring) records executed cases and limitations. The experiment does not assume that a small solar allowance can supply unlimited station-keeping power, or that a fixed station has unlimited retention strength.

My preferred decision sequence is to define the observation task, compare fixed and mobile coverage, and then decide whether sailing saves enough energy and servicing to justify the rig. A paired fixed-plus-mobile system remains a useful contender. Neither low hull cost nor a long deployment is sufficient if the observations miss the events of interest.

The [first numerical screen](simulation-studies.md#persistent-river-monitoring) gives sailing a credible energy-saving role in repeated mapping: sail-only and hybrid completed the 14-day baseline transect schedule, while the equally provisioned solar-electric concept exhausted its usable energy after 15 of 56 circuits. But sail-only lost the observation reach in the imposed calm, and every concept exhausted position or energy support before the three-day calm/cloud stress ended. This supports a paired fixed-reference and mobile-mapper pilot, with hybrid and simpler electric mapping compared using measured power and scientific quality. It does not establish that the current sailboat can meet a multiweek river mission.

## Returning to a dock between surveys

A sheltered charging dock changes the endurance question: the observing system can operate for weeks while its mobile boat makes shorter sorties. The [dock-supported study](simulation-studies.md#dock-supported-electric-and-motor-sailing) compares an electric boat and a boat using sail and motor together. Both return to a shore-powered dock, confirm capture, recharge and redeploy. A fixed sensor could maintain a temporal reference, but its record is not a substitute for missing spatial surveys.

A dock changes both the trip length and the time available for measurement. Its contribution depends on the actual approach, capture, recharge and relaunch cycle.

There is relevant engineering precedent. [Zhang et al. (2018)](https://arxiv.org/abs/1811.11886) demonstrated improved tacking with motor assistance on a model sailboat. [Roboat III](https://doi.org/10.1002/rob.22237) demonstrated autonomous docking in Amsterdam waterways and incorporated a wireless charging interface. These support investigating assistance and docking; neither establishes Gorge wave performance or unattended multiweek sampling. The [source register](../models/evidence/dock-monitoring.sysml) records those transfer limits.

My working comparison is whether wind assistance increases useful coverage enough to justify the rig, its drag and its handling around the dock. Direction matters: favorable upriver sailing does not establish the cost of the return leg or point holding. The [wave-coupled study](simulation-studies.md#waves-apparent-wind-and-the-assistance-envelope) includes apparent wind during combined propulsion and a provisional motion response. It distinguishes navigable conditions from conditions eligible for instrument observations; neither establishes chemical accuracy. The full comparison must include dock infrastructure, charging losses, cleaning, calibration, failed captures and human recovery. A solar-only floating dock would need a separate energy budget.

The wave-coupled transect campaigns give both concepts the same 56 provisionally observed surveys in 14 days. In the favorable aligned-wind case the rig saves about 2.96 kWh of shore energy; the weaker and oblique-wind savings are much smaller. No wider observation-eligibility region is demonstrated. Before adding a rig, I would need measured evidence that its energy or schedule benefit exceeds its installation, docking and maintenance burden. Short, steep waves remain outside the available prediction, so large-wave capability cannot justify that choice yet.

For SC-01, I would score accepted spatial coverage and longest gaps over a common period, and disclose mobile propulsion energy, shore energy, dock downtime and human interventions. Dock cycles and motor assistance are candidate means to deliver that product. The sailing passage is archived.

## How this should shape the campaign

I would begin with a **reference-supported pilot**, built around a shared data product and initially open to different propulsion methods. A HAB task would deliver traceable water samples and paired contact records; a methane task would deliver validated concentration maps or separately qualified flux observations. Each product needs its own reference method and quality criteria. Repeat visits, useful depth and position control, and pairing with fixed stations would address the identified gaps more directly than passage speed alone.

The proposed persistent-observation task would report station-area coverage, the longest observation gap, completed scheduled transects, reserve protection, loss of station, servicing effort and cost per accepted product over weeks. Concentration and flux would be evaluated separately. I would compare the same environmental periods across concepts, including interruptions, before choosing scoring thresholds. The former sailing passage is [archived](archive.md).

```sysml-report BlueDogHABDocuments::Recommendations
```

For affordability, I would compare full campaign cost per quality-accepted matched observation and the coverage achieved, within equivalent products and spatial/temporal support. Counting sensor readings alone rewards oversampling. The accounting includes instruments, deployment, recovery, calibration, maintenance, staff time and analysis, with unsuccessful observations retained. The comparator, quality tolerances, cost target and any scoring weights remain to be agreed.

Bed-material work should begin with a field and laboratory partnership. A surface craft can contribute water and suspended-material samples, but attaching a bottom-contact device is a separate design decision with habitat, handling and safety consequences.

For [SC-01](architecture.md), sailing and motor assistance are alternatives. The site, permissions, recovery method, reference agreement and payload limits still need review before a field deployment.

## What would validate the proposed capability?

The first investigation is to select one question and data user, reconcile the local dataset inventory, and agree the product with a reference-measurement partner. Then compare prototype collection with independent references. For HAB samples, measure contamination, preservation and carryover. For methane, separately test gas concentration response and flux-method validity, including chamber leakage, disturbance and bubble partitioning. Both need timing/depth accuracy, motion effects, missing records and full operating costs. Samples used to fit a proxy relationship must be separated from observations used to test it.

An installed trial must identify the vessel and payload configuration, including mass, drag, power, storage, retention and recovery effects. The existing IC-01 and NR-01 budgets do not include a selected scientific payload. Native model checks establish that each gap has evidence, a data product, a proposed response and an assigned scientific responsibility. They do not establish chemical accuracy or accept an installation. The [water-trial plan](validation-plan.md) explains how those distinct evidence needs enter development.

<details>
<summary>Source and access register</summary>

```sysml-report BlueDogHABDocuments::Sources
```

```sysml-report BlueDogMethaneDocuments::Sources
```

</details>
