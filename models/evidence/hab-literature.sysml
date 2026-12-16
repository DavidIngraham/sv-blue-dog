package BlueDogHABEvidence {
    private import ScalarValues::*;
    doc /* Bounded literature review, accessed 10 December 2026. Peer-reviewed
     * scientific findings and official dataset inventories have different roles.
     * Evidence supports scoped limitations, not universal absence of Columbia data.
     * Paper text is not copied into this repository. */
    part def Source {
        attribute citation : String;
        attribute url : String;
        attribute sourceKind : String;
        attribute inspected : String;
        attribute scope : String;
        attribute finding : String;
        attribute transferLimit : String;
    }
    part stumpf2016 : Source {
        attribute :>> citation = "Stumpf et al. (2016). Challenges for mapping cyanotoxin patterns from remote sensing of cyanobacteria. Harmful Algae 54:160-173.";
        attribute :>> url = "https://doi.org/10.1016/j.hal.2016.01.005";
        attribute :>> sourceKind = "Peer-reviewed review";
        attribute :>> inspected = "USGS publication abstract, https://pubs.usgs.gov/publication/70170957";
        attribute :>> scope = "Remote optical estimation of cyanobacterial pigments and toxin relationships.";
        attribute :>> finding = "Pigment-to-toxin relationships vary; optical bloom measurements need paired toxin observations and standardized methods.";
        attribute :>> transferLimit = "No Gorge-specific algorithm or accepted toxin accuracy is supplied.";
    }
    part carpenter2025 : Source {
        attribute :>> citation = "Carpenter et al. (2025). Reservoir and Riverine Sources of Cyanotoxins in Oregon's Cascade Range Rivers Tapped for Drinking Water Supply. Phycology 5(2):16.";
        attribute :>> url = "https://doi.org/10.3390/phycology5020016";
        attribute :>> sourceKind = "Peer-reviewed regional field study";
        attribute :>> inspected = "Full text, especially sections 7 and 8; https://www.mdpi.com/2673-9410/5/2/16";
        attribute :>> scope = "Oregon Cascade river/reservoir observations, 2016-2020; includes Columbia tributary systems, not a Gorge course survey.";
        attribute :>> finding = "Occurrence sampling leaves toxin production, release and transport unresolved. Extract matrices are not ambient water concentrations; incomplete congener detection and differing mat quantities constrain comparison.";
        attribute :>> transferLimit = "Regional occurrence motivates quantitative sampling; neither local prevalence nor toxin mass flux follows from these extracts.";
    }
    part genzoli2024 : Source {
        attribute :>> citation = "Genzoli et al. (2024). Benthic cyanobacterial proliferations drive anatoxin production throughout the Klamath River watershed, California, USA. Freshwater Science 43(3).";
        attribute :>> url = "https://doi.org/10.1086/731975";
        attribute :>> sourceKind = "Peer-reviewed regional analog field study";
        attribute :>> inspected = "Abstract, methods and discussion at publisher full-text page.";
        attribute :>> scope = "Klamath watershed, summer 2021; outside the Columbia basin.";
        attribute :>> finding = "Mats and transported coarse particles revealed benthic anatoxin sources that water grabs characterized poorly; toxin genes and chemical measurements provide different information.";
        attribute :>> transferLimit = "One drought-season regional analog; no transfer of prevalence, concentrations or environmental thresholds to the Gorge.";
    }
    part kwon2020 : Source {
        attribute :>> citation = "Kwon et al. (2020). Drone-based hyperspectral remote sensing of cyanobacteria using vertical cumulative pigment concentration in a deep reservoir. Remote Sensing of Environment 236:111517.";
        attribute :>> url = "https://doi.org/10.1016/j.rse.2019.111517";
        attribute :>> sourceKind = "Peer-reviewed reservoir method study";
        attribute :>> inspected = "Publisher abstract and introduction.";
        attribute :>> scope = "Drone hyperspectral imagery paired with vertical pigment observations in a deep reservoir.";
        attribute :>> finding = "Vertical pigment structure affects the relationship between reflectance and sampled pigment concentration.";
        attribute :>> transferLimit = "Reservoir method evidence; neither a fixed sampling depth nor its retrieval accuracy is a Gorge allocation.";
    }
    part rome2021 : Source {
        attribute :>> citation = "Rome, Beighley and Faber (2021). Sensor-based detection of algal blooms for public health advisories and long-term monitoring. Science of the Total Environment 767:144984.";
        attribute :>> url = "https://doi.org/10.1016/j.scitotenv.2021.144984";
        attribute :>> sourceKind = "Peer-reviewed river monitoring study";
        attribute :>> inspected = "Indexed abstract, https://pmc.ncbi.nlm.nih.gov/articles/PMC9562998/; full-page retrieval challenged.";
        attribute :>> scope = "Five-year Charles River, Massachusetts observation record.";
        attribute :>> finding = "High-frequency in-situ observations resolve bloom timing missed by sparse sampling; sensor relationships require field calibration.";
        attribute :>> transferLimit = "Site-specific bloom indicator, not direct chemical toxin measurement or Columbia calibration.";
    }
    part wu2025 : Source {
        attribute :>> citation = "Wu et al. (2025). Current Capabilities and Challenges of Remote Sensing in Monitoring Freshwater Cyanobacterial Blooms: A Scoping Review. Remote Sensing 17(5):918.";
        attribute :>> url = "https://doi.org/10.3390/rs17050918";
        attribute :>> sourceKind = "Peer-reviewed scoping review";
        attribute :>> inspected = "Abstract, methods and results, https://www.mdpi.com/2072-4292/17/5/918";
        attribute :>> scope = "80 inland-water remote-sensing studies selected through September 2023.";
        attribute :>> finding = "Pigment retrieval performance depends on waterbody, sensor and method; reported best-model performance is not universal capability.";
        attribute :>> transferLimit = "Review of bloom indicators; no Gorge toxin product validation.";
    }
    part karunakaran2026 : Source {
        attribute :>> citation = "Karunakaran et al. (2026). Initial Assessment of the Detectability of Cyanotoxin Occurrence Using PACE Satellite Observations. Geophysical Research Letters 53:e2026GL122098.";
        attribute :>> url = "https://doi.org/10.1029/2026GL122098";
        attribute :>> sourceKind = "Peer-reviewed remote-sensing method study";
        attribute :>> inspected = "Full abstract, methods, sections 3.3-3.4 and conclusions at publisher.";
        attribute :>> scope = "Western Lake Erie, 2024-2025, paired PACE reflectance and in-situ microcystin.";
        attribute :>> finding = "Learned optical surrogates classify elevated microcystin risk. More matchups, fraction-specific measurements and transfer testing remain needed.";
        attribute :>> transferLimit = "Indirect inference, not toxin optical absorption; Lake Erie classifier performance does not qualify a narrow Columbia reach.";
    }
    part cascadesData : Source {
        attribute :>> citation = "Carpenter and Wise (2023), USGS data release: cyanotoxin extracts from colonies, net tows and SPATT, 2016-2020.";
        attribute :>> url = "https://doi.org/10.5066/P96VPGH7";
        attribute :>> sourceKind = "Official dataset inventory; not a peer-reviewed paper";
        attribute :>> inspected = "ScienceBase catalog inspected; CSV retrieval attempted but failed with HTTP 502. No archived table analysis claimed.";
        attribute :>> scope = "Regional multi-matrix release; paper subset and complete release have different coverage.";
        attribute :>> finding = "Existing toxin, taxonomy, field-parameter and QA tables are available for a targeted coverage audit.";
        attribute :>> transferLimit = "A catalog and table inspection does not establish exhaustive Columbia coverage or equivalent measurement matrices.";
    }
    part regionalData2026 : Source {
        attribute :>> citation = "Carpenter et al. (2026), USGS data release: benthic/planktonic algae, cyanotoxins and pigments, selected water bodies, 2022-2024.";
        attribute :>> url = "https://doi.org/10.5066/P1WVUCGF";
        attribute :>> sourceKind = "Official dataset inventory; not a peer-reviewed paper";
        attribute :>> inspected = "ScienceBase catalog and CSV snapshot: evidence/research/hab/2026-12-10/P1WVUCGF; manifest retains original bytes and SHA-256.";
        attribute :>> scope = "Oregon, Washington, California and New York, including lower Columbia observations; released November 2026.";
        attribute :>> finding = "Site, taxonomy, discrete-toxin, SPATT, pigment and QA tables already exist; local gap claims must account for them.";
        attribute :>> transferLimit = "Multi-region totals are not Columbia sample counts; no claim of complete temporal, depth or paired-sensor coverage.";
    }
    part triCities : Source {
        attribute :>> citation = "USGS Columbia River Tri-Cities HABs Study, project and station inventory accessed 10 December 2026.";
        attribute :>> url = "https://www.usgs.gov/centers/washington-water-science-center/science/columbia-river-tri-cities-habs-study";
        attribute :>> sourceKind = "Official monitoring program description; not a peer-reviewed paper";
        attribute :>> inspected = "Project page and listed stations; individual time-series records not audited.";
        attribute :>> scope = "Columbia near Tri-Cities; stations 12514450, 1247351985 and 1247351910, listed summer/fall deployments 2023-2025.";
        attribute :>> finding = "Existing sonde, satellite and chemical sampling work demonstrates a complementary observation system.";
        attribute :>> transferLimit = "Upstream program, not demonstrated Gorge coverage or an accepted prediction algorithm.";
    }
}
