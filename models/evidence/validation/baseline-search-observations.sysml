package BlueDogEvidenceBaselineSearchObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Immutable historical observations from evidence/runs/2026-10-10-coupled/coupled-sizing-search.json, SHA256 9fb784c2b86c6e766127b3c85efc846d4d5b6c0cb46f0aca77bfc0cb9f08381b. Native cases evaluate these observations separately from current IC-01 inputs. No new solve, qualification or physical acceptance is asserted.*/
    attribute sourceRecord : String = "evidence/runs/2026-10-10-coupled/coupled-sizing-search.json";
    attribute sourceSha256 : String = "9fb784c2b86c6e766127b3c85efc846d4d5b6c0cb46f0aca77bfc0cb9f08381b";
    part record {
        attribute qualified : Boolean = false;
        attribute coarseFeasible : Boolean = true;
        attribute maximumResidual : Real = 8.351845432628125e-05;
        attribute minimumMargin : Real = -6.090754483434324e-06;
        attribute route : Real [*] ordered nonunique = (3.2895386519676855, 0.009999948704045636, 0.05615404038625238, 2.1447693259838427, 0.5049999743520228, 67.95690909218983);
        attribute westerlyRoute : Real [*] ordered nonunique = (3.0099999487040456, 0.2895386519676859, 0.20922245741509493, 2.004999974352023, 0.644769325983843, 56.93598306611317);
        attribute designNames : String [*] ordered nonunique = ("length_m", "beam_m", "bottom_depth_m", "deck_height_m", "sail_m2", "sail_AR", "camber_scale", "wing_thickness_scale", "mast_fraction", "mast_x_fraction", "keel_m2", "keel_span_m", "rudder_m2", "rudder_span_m", "rudder_arm_fraction", "ballast_kg", "battery_Wh", "panel_m2", "wing_torque_Nm", "rudder_torque_Nm", "hull_glass_kg_m2", "wing_glass_kg_m2", "keel_glass_kg_m2", "rudder_glass_kg_m2", "hull_rib_pitch_m", "foil_rib_pitch_m", "battery_x_fraction", "battery_z_fraction", "hull_fullness_exponent");
        attribute designValues : Real [*] ordered nonunique = (1.807443825922969, 0.6542946832285483, 0.05520986971307677, 0.11736969654075137, 1.2797103004630528, 3.9980406361782688, 1.0887307817804102, 2.0, 0.5051499909561392, -0.014819264906112906, 0.1541439428140035, 0.733665597783293, 0.006504336255607736, 0.09494945080100563, 0.65, 11.419036101104718, 202.04795208249863, 0.22484226038869715, 1.47400775527911, 0.05, 0.4373269722857892, 0.4183717523235745, 5.177595530680474, 1.2624198475095523, 0.02168468045316662, 0.22996551066596616, -0.3492051574654379, 0.05, 2.0);
        attribute stateIndices : Integer [*] ordered nonunique = (0, 1, 2, 3, 4, 5, 6, 7);
        attribute scope : String = "Delft upright untrimmed bare-hull regression with explicit coordinate screens; free hull-fullness exponent. Fixed-pitch screening search at the recorded geometry resolution; pending refined free-pitch and uncertainty replay. VSPAERO attached-flow only; independent provisional drag and lift caps. No claim of mission qualification or global optimum.";
        attribute budgetPerPhase : Integer = 40;
    }
    part bound0 {
        attribute name : String = "length_m";
        attribute lower : Real = 0.8;
        attribute upper : Real = 4.0;
        attribute value : Real = 1.807443825922969;
    }
    part bound1 {
        attribute name : String = "beam_m";
        attribute lower : Real = 0.2;
        attribute upper : Real = 1.2;
        attribute value : Real = 0.6542946832285483;
    }
    part bound2 {
        attribute name : String = "bottom_depth_m";
        attribute lower : Real = 0.02;
        attribute upper : Real = 0.3;
        attribute value : Real = 0.05520986971307677;
    }
    part bound3 {
        attribute name : String = "deck_height_m";
        attribute lower : Real = 0.05;
        attribute upper : Real = 0.5;
        attribute value : Real = 0.11736969654075137;
    }
    part bound4 {
        attribute name : String = "sail_m2";
        attribute lower : Real = 0.2;
        attribute upper : Real = 4.0;
        attribute value : Real = 1.2797103004630528;
    }
    part bound5 {
        attribute name : String = "sail_AR";
        attribute lower : Real = 2.0;
        attribute upper : Real = 8.0;
        attribute value : Real = 3.9980406361782688;
    }
    part bound6 {
        attribute name : String = "camber_scale";
        attribute lower : Real = 0.5;
        attribute upper : Real = 1.5;
        attribute value : Real = 1.0887307817804102;
    }
    part bound7 {
        attribute name : String = "wing_thickness_scale";
        attribute lower : Real = 0.5;
        attribute upper : Real = 2.0;
        attribute value : Real = 2.0;
    }
    part bound8 {
        attribute name : String = "mast_fraction";
        attribute lower : Real = 0.1;
        attribute upper : Real = 0.9;
        attribute value : Real = 0.5051499909561392;
    }
    part bound9 {
        attribute name : String = "mast_x_fraction";
        attribute lower : Real = -0.4;
        attribute upper : Real = 0.4;
        attribute value : Real = -0.014819264906112906;
    }
    part bound10 {
        attribute name : String = "keel_m2";
        attribute lower : Real = 0.02;
        attribute upper : Real = 0.5;
        attribute value : Real = 0.1541439428140035;
    }
    part bound11 {
        attribute name : String = "keel_span_m";
        attribute lower : Real = 0.15;
        attribute upper : Real = 1.1;
        attribute value : Real = 0.733665597783293;
    }
    part bound12 {
        attribute name : String = "rudder_m2";
        attribute lower : Real = 0.005;
        attribute upper : Real = 0.2;
        attribute value : Real = 0.006504336255607736;
    }
    part bound13 {
        attribute name : String = "rudder_span_m";
        attribute lower : Real = 0.08;
        attribute upper : Real = 0.6;
        attribute value : Real = 0.09494945080100563;
    }
    part bound14 {
        attribute name : String = "rudder_arm_fraction";
        attribute lower : Real = 0.25;
        attribute upper : Real = 0.65;
        attribute value : Real = 0.65;
    }
    part bound15 {
        attribute name : String = "ballast_kg";
        attribute lower : Real = 0.5;
        attribute upper : Real = 14.5;
        attribute value : Real = 11.419036101104718;
    }
    part bound16 {
        attribute name : String = "battery_Wh";
        attribute lower : Real = 50.0;
        attribute upper : Real = 1000.0;
        attribute value : Real = 202.04795208249863;
    }
    part bound17 {
        attribute name : String = "panel_m2";
        attribute lower : Real = 0.05;
        attribute upper : Real = 1.0;
        attribute value : Real = 0.22484226038869715;
    }
    part bound18 {
        attribute name : String = "wing_torque_Nm";
        attribute lower : Real = 0.05;
        attribute upper : Real = 20.0;
        attribute value : Real = 1.47400775527911;
    }
    part bound19 {
        attribute name : String = "rudder_torque_Nm";
        attribute lower : Real = 0.05;
        attribute upper : Real = 10.0;
        attribute value : Real = 0.05;
    }
    part bound20 {
        attribute name : String = "hull_glass_kg_m2";
        attribute lower : Real = 0.2;
        attribute upper : Real = 4.0;
        attribute value : Real = 0.4373269722857892;
    }
    part bound21 {
        attribute name : String = "wing_glass_kg_m2";
        attribute lower : Real = 0.2;
        attribute upper : Real = 4.0;
        attribute value : Real = 0.4183717523235745;
    }
    part bound22 {
        attribute name : String = "keel_glass_kg_m2";
        attribute lower : Real = 0.2;
        attribute upper : Real = 8.0;
        attribute value : Real = 5.177595530680474;
    }
    part bound23 {
        attribute name : String = "rudder_glass_kg_m2";
        attribute lower : Real = 0.2;
        attribute upper : Real = 4.0;
        attribute value : Real = 1.2624198475095523;
    }
    part bound24 {
        attribute name : String = "hull_rib_pitch_m";
        attribute lower : Real = 0.01;
        attribute upper : Real = 0.23;
        attribute value : Real = 0.02168468045316662;
    }
    part bound25 {
        attribute name : String = "foil_rib_pitch_m";
        attribute lower : Real = 0.01;
        attribute upper : Real = 0.23;
        attribute value : Real = 0.22996551066596616;
    }
    part bound26 {
        attribute name : String = "battery_x_fraction";
        attribute lower : Real = -0.35;
        attribute upper : Real = 0.35;
        attribute value : Real = -0.3492051574654379;
    }
    part bound27 {
        attribute name : String = "battery_z_fraction";
        attribute lower : Real = 0.05;
        attribute upper : Real = 0.9;
        attribute value : Real = 0.05;
    }
    part bound28 {
        attribute name : String = "hull_fullness_exponent";
        attribute lower : Real = 1.0;
        attribute upper : Real = 2.0;
        attribute value : Real = 2.0;
    }
    part state0 {
        attribute values : Real [*] ordered nonunique = (1.473744226873026, 29.54275980322864, 7.99210306131944, 3.174663131741209, -4.247463469626872, 18.115265772916032);
    }
    part state1 {
        attribute values : Real [*] ordered nonunique = (1.4735662485915597, -29.572632565250906, -8.448384290286509, -3.1747263846749405, 4.2465769484656875, -18.080548971661543);
    }
    part state2 {
        attribute values : Real [*] ordered nonunique = (1.4569882485188639, 153.00590574411132, 7.404259269208389, -0.712230156704063, -1.9411722712989352, -3.128231298197946);
    }
    part state3 {
        attribute values : Real [*] ordered nonunique = (1.5157027600686737, -144.96958945270882, -7.23225695229096, 0.5245071642183277, 1.5360783854469418, 2.5413472392781813);
    }
    part state4 {
        attribute values : Real [*] ordered nonunique = (1.6959612147357885, 29.49808466927969, 3.991324582616887, 4.764865520674231, 3.2746652938536407, 35.38718590457111);
    }
    part state5 {
        attribute values : Real [*] ordered nonunique = (1.6882543211568137, -29.195054844728787, -4.000342211346712, -4.584070708822104, -3.945674201666016, -34.254478256779436);
    }
    part state6 {
        attribute values : Real [*] ordered nonunique = (1.8312149049987452, 156.0550960821949, 6.03150989906376, -1.3727058376909156, -2.3626938405533267, -11.640797665130037);
    }
    part state7 {
        attribute values : Real [*] ordered nonunique = (1.8692887946966021, -155.87767742298925, -7.650876832402577, 1.3675857699357898, 3.4256611921412485, 12.448946637923491);
    }
}
