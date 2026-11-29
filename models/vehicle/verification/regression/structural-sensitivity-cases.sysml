package BlueDogRegressionStructuralSensitivity {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Input variants for native-versus-adapter comparisons. Expected results come from fresh native execution; no engineering acceptance is asserted.*/
    part specimen {
        doc /* Synthetic numerical structural specimen; external geometry and design values are supplied explicitly.*/
    }
    analysis Inputs {
        doc /* Synthetic 2026-11-27 geometry observation for native structural regression, not current physical evidence. Captured configuration model hash 588661b6da561d1b15d9a981a1458a912b20b500439d107fe00c2440a759bc13. Geometry source fingerprints {"tools/boat_analysis/geometry/hull.py": "3283eff52a85487addeea0eccda1c2aa7b44e3146e6a59208bc98eec8894f525", "tools/boat_analysis/geometry/laminate.py": "42ef36bd3104860234c4202301cef2365134ad8cee17dc2d569f456a3ca75d1f", "tools/boat_analysis/geometry/vessel.py": "305aff92518679c82f02944da21b040c0774f1a577c2de39108590d5c981b0c6", "tools/boat_analysis/model/vessel.py": "c0069af1434ec6e11ec3ee7d2f73554da77b2f0793684b689e285b085d898e5f"}*/
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute design : Real [29] ordered nonunique = (2,0.6044368037,0.0526435889,0.1632073911,1.1782673035,5.2091181581,1,1,0.5,-0.017302668,0.1417761386,0.714819707,0.0120845842,0.1281684078,0.5,11.6735943,207.468273,0.231023582,0.80857335,0.80857335,0.6,0.4,4.8,0.4,0.02975075,0.04,0,0.1,1.8);
        out attribute parameters : Real [41] ordered nonunique = (1.0,0.4,0.8,1.0,0.1,0.0,0.02,0.98,0.5,0.05,4.570486111111111,0.6,140.0,1.0,0.04,0.9,0.7,1.4,0.25,0.6,0.15,0.2,2.5,0.6,1.0,1.15,0.8,0.7,0.012,1.5e-05,1e-06,1000.0,1.225,7800.0,9.80665,1.5,15.0,0.6,0.15,0.0,0.3);
        out attribute mass : Real [21] ordered nonunique = (32.2992521718684,7.2393092212653505,4.505333068448055,3.1220038750413304,0.04247630239937877,1.4819162357142859,0.462047164,0.3212860025,0.2012860025,3.25,-0.012716939979321155,-0.004278999107664233,-0.12513034589322045,0.004855753474070897,0.002823939079211448,0.0019339756074109938,2.569081778120018e-05,0.0007437686939182453,0.0004958457959454969,0.005950149551345962,0.0004958457959454969);
        out attribute geometry : Real [60] ordered nonunique = (2.3327358018323765,-6.135057671583264e-17,-7.250522702780222e-18,0.07044226164008474,0.15571315032957472,-7.38058603529747e-17,-1.8277394662882883e-18,0.06644956791175345,0.013579623316510863,0.11578987706626091,0.1230023151473093,1.556278408333266,2.4529428413717285,-0.03459105800735806,-0.029853211548496888,1.401929878762001,0.03132402735369914,-0.034619838667943006,-0.034515942539447696,1.401929878761923,0.0003790151023674057,0.011340915982834864,0.01264368236860821,0.979902884145641,0.2962438611545861,1.829915003571577e-18,1.4296210965402946e-21,-0.41005344239999963,0.002639139270560166,8.96655331072932e-18,5.202907751611671e-19,-0.4100534424000002,3.749895201707385e-05,0.0031510932373556917,0.0036920348511882374,0.4041016057946249,0.0262902873769211,-1.0,-4.027309283037104e-21,-0.11672779280000001,0.00010693871801932217,-0.9999999999999997,9.57217392347472e-20,-0.11672779279999987,4.028574683108216e-06,0.0007121138720924707,0.0008343609775210312,0.1921032323370404,0.0,0.0,-0.8211777837032416,0.8086566181214008,1.001597877373755e-05,8.54282894710262e-05,1.836898049383564e-07,5.508422079386677e-06,1.1892476324220567e-07,9.99342640391696e-06,1.7976632325432688e-09,3.1776522118660876e-07);
        out attribute structure : Real [12] ordered nonunique = (10000000000,50000000,10000,100,0.05,1,1.2,0.02,0.005,0.01,2,0.02);
    }
    analysis def MaterialResponse {
        doc /* Native structural invariants accept externally supplied geometry; no numerical geometry algorithm is reproduced here.*/
        subject specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute design : Real [29] ordered nonunique;
        in attribute parameters : Real [41] ordered nonunique;
        in attribute mass : Real [21] ordered nonunique;
        in attribute geometry : Real [60] ordered nonunique;
        in attribute structure : Real [12] ordered nonunique;
        in attribute loads : Real [3] ordered nonunique default = (50,60,10);
        in attribute waterline : Real default = 0;
        out attribute nominal : Real [27] ordered nonunique = MechanicsStructuresCalculations::DesignMargins(design,parameters,mass,geometry,structure,loads,waterline);
    }
    analysis materialResponse : BlueDogRegressionStructuralSensitivity::MaterialResponse {
        subject specimen :>> BlueDogRegressionStructuralSensitivity::MaterialResponse::specimen = BlueDogRegressionStructuralSensitivity::specimen;
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant materialResponse: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata scenarioUse : BlueDogRegression::IntendedUse;
        in attribute design :>> BlueDogRegressionStructuralSensitivity::MaterialResponse::design = Inputs.design;
        in attribute parameters :>> BlueDogRegressionStructuralSensitivity::MaterialResponse::parameters = Inputs.parameters;
        in attribute mass :>> BlueDogRegressionStructuralSensitivity::MaterialResponse::mass = Inputs.mass;
        in attribute geometry :>> BlueDogRegressionStructuralSensitivity::MaterialResponse::geometry = Inputs.geometry;
        in attribute structure :>> BlueDogRegressionStructuralSensitivity::MaterialResponse::structure = Inputs.structure;
    }
    analysis def DeckArea {
        doc /* Native structural invariants accept externally supplied geometry; no numerical geometry algorithm is reproduced here.*/
        subject specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute design : Real [29] ordered nonunique;
        in attribute parameters : Real [41] ordered nonunique;
        in attribute mass : Real [21] ordered nonunique;
        in attribute geometry : Real [60] ordered nonunique;
        in attribute structure : Real [12] ordered nonunique;
        in attribute loads : Real [3] ordered nonunique default = (50,60,10);
        in attribute waterline : Real default = 0;
        out attribute nominal : Real [27] ordered nonunique = MechanicsStructuresCalculations::DesignMargins(design,parameters,mass,geometry,structure,loads,waterline);
    }
    analysis deckArea : BlueDogRegressionStructuralSensitivity::DeckArea {
        subject specimen :>> BlueDogRegressionStructuralSensitivity::DeckArea::specimen = BlueDogRegressionStructuralSensitivity::specimen;
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant deckArea: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata scenarioUse : BlueDogRegression::IntendedUse;
        in attribute design :>> BlueDogRegressionStructuralSensitivity::DeckArea::design = Inputs.design;
        in attribute parameters :>> BlueDogRegressionStructuralSensitivity::DeckArea::parameters = Inputs.parameters;
        in attribute mass :>> BlueDogRegressionStructuralSensitivity::DeckArea::mass = Inputs.mass;
        in attribute geometry :>> BlueDogRegressionStructuralSensitivity::DeckArea::geometry = Inputs.geometry;
        in attribute structure :>> BlueDogRegressionStructuralSensitivity::DeckArea::structure = Inputs.structure;
    }
    analysis def FiniteSection {
        doc /* Native structural invariants accept externally supplied geometry; no numerical geometry algorithm is reproduced here.*/
        subject specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute design : Real [29] ordered nonunique;
        in attribute parameters : Real [41] ordered nonunique;
        in attribute mass : Real [21] ordered nonunique;
        in attribute geometry : Real [60] ordered nonunique;
        in attribute structure : Real [12] ordered nonunique;
        in attribute loads : Real [3] ordered nonunique default = (50,60,10);
        in attribute waterline : Real default = 0;
        out attribute nominal : Real [27] ordered nonunique = MechanicsStructuresCalculations::DesignMargins(design,parameters,mass,geometry,structure,loads,waterline);
    }
    analysis finiteSection : BlueDogRegressionStructuralSensitivity::FiniteSection {
        subject specimen :>> BlueDogRegressionStructuralSensitivity::FiniteSection::specimen = BlueDogRegressionStructuralSensitivity::specimen;
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant finiteSection: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata scenarioUse : BlueDogRegression::IntendedUse;
        in attribute design :>> BlueDogRegressionStructuralSensitivity::FiniteSection::design = Inputs.design;
        in attribute parameters :>> BlueDogRegressionStructuralSensitivity::FiniteSection::parameters = Inputs.parameters;
        in attribute mass :>> BlueDogRegressionStructuralSensitivity::FiniteSection::mass = Inputs.mass;
        in attribute geometry :>> BlueDogRegressionStructuralSensitivity::FiniteSection::geometry = Inputs.geometry;
        in attribute structure :>> BlueDogRegressionStructuralSensitivity::FiniteSection::structure = Inputs.structure;
    }
}
