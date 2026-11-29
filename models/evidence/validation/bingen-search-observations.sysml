package BlueDogEvidenceBingenSearchObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Immutable historical observations from evidence/runs/2026-10-12-bingen/coupled-sizing-search.json, SHA256 cdb8e2991d3b78421667b9472497555e7f2d867daa3304b0577efb36cc8adffb. Native cases evaluate these observations separately from current IC-01 inputs. No new solve, qualification or physical acceptance is asserted.*/
    attribute sourceRecord : String = "evidence/runs/2026-10-12-bingen/coupled-sizing-search.json";
    attribute sourceSha256 : String = "cdb8e2991d3b78421667b9472497555e7f2d867daa3304b0577efb36cc8adffb";
    part record {
        attribute qualified : Boolean = false;
        attribute coarseFeasible : Boolean = true;
        attribute maximumResidual : Real = 1.966321404311966e-08;
        attribute minimumMargin : Real = -1.2707505936404573e-08;
        attribute route : Real [*] ordered nonunique = (3.078494812724518, -0.5330726290799683, 1.0, 2.039247406362259, 0.23346368546001584, 43.6173129105297);
        attribute westerlyRoute : Real [*] ordered nonunique = (2.4669273709200317, 0.07849481272451797, 1.0, 1.7334636854600158, 0.539247406362259, 22.21495048649009);
        attribute designNames : String [*] ordered nonunique = ("length_m", "beam_m", "bottom_depth_m", "deck_height_m", "sail_m2", "sail_AR", "camber_scale", "wing_thickness_scale", "mast_fraction", "mast_x_fraction", "keel_m2", "keel_span_m", "rudder_m2", "rudder_span_m", "rudder_arm_fraction", "ballast_kg", "battery_Wh", "panel_m2", "wing_torque_Nm", "rudder_torque_Nm", "hull_glass_kg_m2", "wing_glass_kg_m2", "keel_glass_kg_m2", "rudder_glass_kg_m2", "hull_rib_pitch_m", "foil_rib_pitch_m", "battery_x_fraction", "battery_z_fraction", "hull_fullness_exponent");
        attribute designValues : Real [*] ordered nonunique = (2.009273606288621, 0.6079448009988209, 0.052980023908892906, 0.16285437007218445, 1.1749947436992398, 2.9897220605843415, 1.0001651734277246, 1.2029291216922127, 0.5001564030467686, -0.017055895322377945, 0.14785705608104413, 0.7081023034035472, 0.01250616472159935, 0.12822691546838755, 0.49984320901593, 11.668930280578605, 208.20669848542397, 0.2309760995501735, 0.8458142248162706, 0.8143950107352065, 0.6034170960908286, 0.45241145604172167, 4.80809991405666, 0.6028199503279481, 0.029734176171558116, 0.04046312096151844, -0.3464999999999999, 0.09996351462010859, 1.8000691642287374);
        attribute stateIndices : Integer [*] ordered nonunique = (0, 1, 2, 3, 4, 5, 6, 7);
        attribute scope : String = "Delft upright untrimmed bare-hull regression with explicit coordinate screens; free hull-fullness exponent. Fixed-pitch screening search at the recorded geometry resolution; pending refined free-pitch and uncertainty replay. VSPAERO attached-flow only; independent provisional drag and lift caps. No claim of mission qualification or global optimum.";
        attribute budgetPerPhase : Integer = 40;
        attribute seed : Real [*] ordered nonunique = (0.377898001965194, 0.4079448009988209, 0.11778579967461755, 0.25078748904929876, 0.25657756413137894, 0.16495367676405695, 0.5001651734277247, 0.46861941446147515, 0.5001955038084607, 0.47868013084702754, 0.26636886683550864, 0.5874761088458391, 0.03849315241845821, 0.09274406820843757, 0.624608022539825, 0.7977807343270432, 0.16653336682676206, 0.1905011574212353, 0.0398904373341489, 0.07682361916936749, 0.1061623937081128, 0.06642406737940044, 0.5907820402636743, 0.10600525008630211, 0.08970080077980962, 0.13846873164326565, 0.0050000000000001155, 0.05878060543542187, 0.8000691642287374, 0.2356316723672222, 0.395329489896943, 0.8577979234205104, 0.5801636674506647, 0.4819427272271144, 0.6711548412056941, 0.2399968103929326, 0.4347571642786962, 0.8398371932331852, 0.5729886612318151, 0.47870238968165846, 0.6585246225745984, 0.24246882394629807, 0.6547705716060892, 0.9386397870886622, 0.48330249308723805, 0.4781796610192199, 0.46866117666479035, 0.24218759090196923, 0.6525135260148954, 0.9694976037642833, 0.48390681464726376, 0.4698063687184335, 0.468975316708454, 0.2921756949884049, 0.26308461775415853, 0.7343077443195313, 0.6286565367533586, 0.5438880835510073, 0.9998062466552585, 0.28634934093369185, 0.24744976400943128, 0.7126249349658916, 0.6262679249875448, 0.5389977966513483, 0.968489674814512, 0.31939151543706595, 0.7733075424602005, 0.8390828546149744, 0.4611721823785112, 0.4858979447520942, 0.3584436388100724, 0.31407999282665644, 0.7766605609515307, 0.8191041460397587, 0.4611713259426149, 0.48320778028076894, 0.3628652867047779);
        attribute initial : Real [*] ordered nonunique = (0.377898001965194, 0.4079448009988209, 0.11778579967461755, 0.25078748904929876, 0.25657756413137894, 0.16495367676405695, 0.5001651734277247, 0.46861941446147515, 0.5001955038084607, 0.47868013084702754, 0.26636886683550864, 0.5874761088458391, 0.03849315241845821, 0.09274406820843757, 0.624608022539825, 0.7977807343270432, 0.16653336682676206, 0.1905011574212353, 0.0398904373341489, 0.07682361916936749, 0.1061623937081128, 0.06642406737940044, 0.5907820402636743, 0.10600525008630211, 0.08970080077980962, 0.13846873164326565, 0.0050000000000001155, 0.05878060543542187, 0.8000691642287374, 0.2356316723672222, 0.395329489896943, 0.8577979234205104, 0.5801636674506647, 0.4819427272271144, 0.6711548412056941, 0.2399968103929326, 0.4347571642786962, 0.8398371932331852, 0.5729886612318151, 0.47870238968165846, 0.6585246225745984, 0.24246882394629807, 0.6547705716060892, 0.9386397870886622, 0.48330249308723805, 0.4781796610192199, 0.46866117666479035, 0.24218759090196923, 0.6525135260148954, 0.9694976037642833, 0.48390681464726376, 0.4698063687184335, 0.468975316708454, 0.2921756949884049, 0.26308461775415853, 0.7343077443195313, 0.6286565367533586, 0.5438880835510073, 0.9998062466552585, 0.28634934093369185, 0.24744976400943128, 0.7126249349658916, 0.6262679249875448, 0.5389977966513483, 0.968489674814512, 0.31939151543706595, 0.7733075424602005, 0.8390828546149744, 0.4611721823785112, 0.4858979447520942, 0.3584436388100724, 0.31407999282665644, 0.7766605609515307, 0.8191041460397587, 0.4611713259426149, 0.48320778028076894, 0.3628652867047779);
        attribute resumed : Boolean = true;
        attribute routeProfile : String = "challenge";
        attribute requiresEastProgress : Boolean = false;
        attribute energyConstraintScope : String = "Instantaneous peak power only; finite storage/reserve requires chronological mission replay";
    }
    part bound0 {
        attribute name : String = "length_m";
        attribute lower : Real = 0.8;
        attribute upper : Real = 4.0;
        attribute value : Real = 2.009273606288621;
    }
    part bound1 {
        attribute name : String = "beam_m";
        attribute lower : Real = 0.2;
        attribute upper : Real = 1.2;
        attribute value : Real = 0.6079448009988209;
    }
    part bound2 {
        attribute name : String = "bottom_depth_m";
        attribute lower : Real = 0.02;
        attribute upper : Real = 0.3;
        attribute value : Real = 0.052980023908892906;
    }
    part bound3 {
        attribute name : String = "deck_height_m";
        attribute lower : Real = 0.05;
        attribute upper : Real = 0.5;
        attribute value : Real = 0.16285437007218445;
    }
    part bound4 {
        attribute name : String = "sail_m2";
        attribute lower : Real = 0.2;
        attribute upper : Real = 4.0;
        attribute value : Real = 1.1749947436992398;
    }
    part bound5 {
        attribute name : String = "sail_AR";
        attribute lower : Real = 2.0;
        attribute upper : Real = 8.0;
        attribute value : Real = 2.9897220605843415;
    }
    part bound6 {
        attribute name : String = "camber_scale";
        attribute lower : Real = 0.5;
        attribute upper : Real = 1.5;
        attribute value : Real = 1.0001651734277246;
    }
    part bound7 {
        attribute name : String = "wing_thickness_scale";
        attribute lower : Real = 0.5;
        attribute upper : Real = 2.0;
        attribute value : Real = 1.2029291216922127;
    }
    part bound8 {
        attribute name : String = "mast_fraction";
        attribute lower : Real = 0.1;
        attribute upper : Real = 0.9;
        attribute value : Real = 0.5001564030467686;
    }
    part bound9 {
        attribute name : String = "mast_x_fraction";
        attribute lower : Real = -0.4;
        attribute upper : Real = 0.4;
        attribute value : Real = -0.017055895322377945;
    }
    part bound10 {
        attribute name : String = "keel_m2";
        attribute lower : Real = 0.02;
        attribute upper : Real = 0.5;
        attribute value : Real = 0.14785705608104413;
    }
    part bound11 {
        attribute name : String = "keel_span_m";
        attribute lower : Real = 0.15;
        attribute upper : Real = 1.1;
        attribute value : Real = 0.7081023034035472;
    }
    part bound12 {
        attribute name : String = "rudder_m2";
        attribute lower : Real = 0.005;
        attribute upper : Real = 0.2;
        attribute value : Real = 0.01250616472159935;
    }
    part bound13 {
        attribute name : String = "rudder_span_m";
        attribute lower : Real = 0.08;
        attribute upper : Real = 0.6;
        attribute value : Real = 0.12822691546838755;
    }
    part bound14 {
        attribute name : String = "rudder_arm_fraction";
        attribute lower : Real = 0.25;
        attribute upper : Real = 0.65;
        attribute value : Real = 0.49984320901593;
    }
    part bound15 {
        attribute name : String = "ballast_kg";
        attribute lower : Real = 0.5;
        attribute upper : Real = 14.5;
        attribute value : Real = 11.668930280578605;
    }
    part bound16 {
        attribute name : String = "battery_Wh";
        attribute lower : Real = 50.0;
        attribute upper : Real = 1000.0;
        attribute value : Real = 208.20669848542397;
    }
    part bound17 {
        attribute name : String = "panel_m2";
        attribute lower : Real = 0.05;
        attribute upper : Real = 1.0;
        attribute value : Real = 0.2309760995501735;
    }
    part bound18 {
        attribute name : String = "wing_torque_Nm";
        attribute lower : Real = 0.05;
        attribute upper : Real = 20.0;
        attribute value : Real = 0.8458142248162706;
    }
    part bound19 {
        attribute name : String = "rudder_torque_Nm";
        attribute lower : Real = 0.05;
        attribute upper : Real = 10.0;
        attribute value : Real = 0.8143950107352065;
    }
    part bound20 {
        attribute name : String = "hull_glass_kg_m2";
        attribute lower : Real = 0.2;
        attribute upper : Real = 4.0;
        attribute value : Real = 0.6034170960908286;
    }
    part bound21 {
        attribute name : String = "wing_glass_kg_m2";
        attribute lower : Real = 0.2;
        attribute upper : Real = 4.0;
        attribute value : Real = 0.45241145604172167;
    }
    part bound22 {
        attribute name : String = "keel_glass_kg_m2";
        attribute lower : Real = 0.2;
        attribute upper : Real = 8.0;
        attribute value : Real = 4.80809991405666;
    }
    part bound23 {
        attribute name : String = "rudder_glass_kg_m2";
        attribute lower : Real = 0.2;
        attribute upper : Real = 4.0;
        attribute value : Real = 0.6028199503279481;
    }
    part bound24 {
        attribute name : String = "hull_rib_pitch_m";
        attribute lower : Real = 0.01;
        attribute upper : Real = 0.23;
        attribute value : Real = 0.029734176171558116;
    }
    part bound25 {
        attribute name : String = "foil_rib_pitch_m";
        attribute lower : Real = 0.01;
        attribute upper : Real = 0.23;
        attribute value : Real = 0.04046312096151844;
    }
    part bound26 {
        attribute name : String = "battery_x_fraction";
        attribute lower : Real = -0.35;
        attribute upper : Real = 0.35;
        attribute value : Real = -0.3464999999999999;
    }
    part bound27 {
        attribute name : String = "battery_z_fraction";
        attribute lower : Real = 0.05;
        attribute upper : Real = 0.9;
        attribute value : Real = 0.09996351462010859;
    }
    part bound28 {
        attribute name : String = "hull_fullness_exponent";
        attribute lower : Real = 1.0;
        attribute upper : Real = 2.0;
        attribute value : Real = 1.8000691642287374;
    }
    part state0 {
        attribute values : Real [*] ordered nonunique = (1.3310320273626666, 46.88240531299212, 6.293575081046125, 1.9239280188159533, -0.9028636386442805, 6.846193648227764);
    }
    part state1 {
        attribute values : Real [*] ordered nonunique = (1.3519846898860763, -49.56348717095134, -6.078046318798222, -1.7517278695635632, 1.0648805159170784, -6.340984902983937);
    }
    part state2 {
        attribute values : Real [*] ordered nonunique = (1.3638503549422307, 147.38164572848714, 7.263677445063948, -0.4007401659062868, -1.0910169490390054, -1.2535529334083861);
    }
    part state3 {
        attribute values : Real [*] ordered nonunique = (1.3625004363294522, -147.20108208119163, -7.633971245171399, 0.3862364484656702, 1.509681564078324, 1.2409873316618416);
    }
    part state4 {
        attribute values : Real [*] ordered nonunique = (1.6024433359443435, 37.889754007282775, 4.811692931834376, 3.0877568820806083, 2.194404177550364, 19.992249866210344);
    }
    part state5 {
        attribute values : Real [*] ordered nonunique = (1.5744768364817208, -36.82658395264133, -4.551499219590699, -3.030430199701076, -1.9498898325674148, -18.739586992580477);
    }
    part state6 {
        attribute values : Real [*] ordered nonunique = (1.7330792740979164, 156.86460339681605, 6.0689942553796925, -0.9318676229157319, -0.7051027623952919, -5.662254447597103);
    }
    part state7 {
        attribute values : Real [*] ordered nonunique = (1.7075839655679508, -157.13284487612245, -5.829249752477104, 0.9318881773772425, 0.8396109859615528, 5.4853885318088835);
    }
}
