package BlueDogEvidenceConvergenceObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Immutable historical observations from evidence/runs/2026-10-11-conservative/wing-convergence.json, SHA256 b318262b656fd935012a55e10b5d62d9218d11dd7871ffb0a94cf6d7b48d9e9b. Native cases evaluate these observations separately from current IC-01 inputs. No new solve, qualification or physical acceptance is asserted.*/
    attribute sourceRecord : String = "evidence/runs/2026-10-11-conservative/wing-convergence.json";
    attribute sourceSha256 : String = "b318262b656fd935012a55e10b5d62d9218d11dd7871ffb0a94cf6d7b48d9e9b";
    part record {
        attribute validated : Boolean = false;
        attribute tolerances : Real [*] ordered nonunique = (0.03, 0.01, 0.02);
        attribute caseIndices : Integer [*] ordered nonunique = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14);
    }
    part sample0 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 0;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.368999086928, 0.626415554149, 0.880749637167, 1.126922966679);
        attribute CDi : Real [*] ordered nonunique = (0.011223797152, 0.032215719603, 0.064269413125, 0.105963595567);
        attribute CMytot : Real [*] ordered nonunique = (-0.144072617664, -0.07314281163, -0.00331555414, 0.065288031195);
    }
    part sample1 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 0;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.368869536422, 0.626209667176, 0.880442446844, 1.127340795257);
        attribute CDi : Real [*] ordered nonunique = (0.011240525892, 0.032100426833, 0.064499909178, 0.106362813676);
        attribute CMytot : Real [*] ordered nonunique = (-0.144109734928, -0.073315343133, -0.003407745909, 0.065230631134);
    }
    part sample2 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 0;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.368586149352, 0.625112185166, 0.880206763232, 1.126836777013);
        attribute CDi : Real [*] ordered nonunique = (0.011186294124, 0.032205145053, 0.063928114946, 0.105516106641);
        attribute CMytot : Real [*] ordered nonunique = (-0.144224617869, -0.073519665349, -0.003467686696, 0.065086203556);
    }
    part sample3 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 0;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.345474788968, 0.599142815102, 0.847961291147, 1.090015981992);
        attribute CDi : Real [*] ordered nonunique = (0.010205657533, 0.031301860554, 0.063656121199, 0.106630374089);
        attribute CMytot : Real [*] ordered nonunique = (-0.137368666585, -0.069269852013, -0.002234423655, 0.063204033902);
    }
    part sample4 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 0;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.331706789267, 0.583163513931, 0.830252478112, 1.077363624402);
        attribute CDi : Real [*] ordered nonunique = (0.010420176998, 0.032436902946, 0.066429412476, 0.113056205839);
        attribute CMytot : Real [*] ordered nonunique = (-0.134213438109, -0.067123241165, -0.001420886426, 0.062567718331);
    }
    part sample5 {
        attribute reverseChord : Boolean = true;
        attribute beta : Integer = 0;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.340389632687, 0.598350609836, 0.853513706183, 1.10097642946);
        attribute CDi : Real [*] ordered nonunique = (0.009511891292, 0.029318241886, 0.060233592731, 0.10097978436);
        attribute CMytot : Real [*] ordered nonunique = (-0.138669941531, -0.067793968184, 0.001863305342, 0.070125089369);
    }
    part sample6 {
        attribute reverseChord : Boolean = true;
        attribute beta : Integer = 0;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.340278510213, 0.598422643305, 0.853518401877, 1.101676558592);
        attribute CDi : Real [*] ordered nonunique = (0.009522535685, 0.029292348707, 0.060080469865, 0.101512410974);
        attribute CMytot : Real [*] ordered nonunique = (-0.1386999519, -0.067862524329, 0.001731221203, 0.070115862362);
    }
    part sample7 {
        attribute reverseChord : Boolean = true;
        attribute beta : Integer = 0;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.339995233259, 0.598563770367, 0.85248346152, 1.100349139026);
        attribute CDi : Real [*] ordered nonunique = (0.009477573321, 0.029253432604, 0.060099863099, 0.100655701259);
        attribute CMytot : Real [*] ordered nonunique = (-0.13880744231, -0.067801635546, 0.001769248991, 0.069873402584);
    }
    part sample8 {
        attribute reverseChord : Boolean = true;
        attribute beta : Integer = 0;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.307692422843, 0.561277352438, 0.811991823077, 1.054304553265);
        attribute CDi : Real [*] ordered nonunique = (0.008041517776, 0.027444446003, 0.058026489162, 0.099182788433);
        attribute CMytot : Real [*] ordered nonunique = (-0.131037714554, -0.063054392243, 0.004021442179, 0.069206073881);
    }
    part sample9 {
        attribute reverseChord : Boolean = true;
        attribute beta : Integer = 0;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.290582122064, 0.542367441314, 0.791420710726, 1.035913516939);
        attribute CDi : Real [*] ordered nonunique = (0.008003143767, 0.028210978196, 0.060190513729, 0.10449059896);
        attribute CMytot : Real [*] ordered nonunique = (-0.127656048083, -0.060651052689, 0.005578615179, 0.069129485163);
    }
    part sample10 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 20;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.323465105448, 0.547245456825, 0.765969819218, 0.982151949195);
        attribute CDi : Real [*] ordered nonunique = (0.009791494575, 0.027848521677, 0.05477150074, 0.091791495865);
        attribute CMytot : Real [*] ordered nonunique = (-0.127781051767, -0.065442329802, -0.00354598578, 0.055898576594);
    }
    part sample11 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 20;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.3233217092, 0.546425676832, 0.76558093127, 0.983644580548);
        attribute CDi : Real [*] ordered nonunique = (0.009803368434, 0.027829519521, 0.054527884738, 0.092615596746);
        attribute CMytot : Real [*] ordered nonunique = (-0.127825348179, -0.065462213312, -0.003816092424, 0.056147078937);
    }
    part sample12 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 20;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.323190397243, 0.546824187065, 0.766408681009, 0.980600165323);
        attribute CDi : Real [*] ordered nonunique = (0.009760837105, 0.027899800833, 0.054845579026, 0.091680207869);
        attribute CMytot : Real [*] ordered nonunique = (-0.127898485831, -0.065382863754, -0.003482000077, 0.055404179544);
    }
    part sample13 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 20;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.301258002298, 0.521478778019, 0.738770110678, 0.946805149171);
        attribute CDi : Real [*] ordered nonunique = (0.008880854145, 0.027068380551, 0.054542211775, 0.091626431736);
        attribute CMytot : Real [*] ordered nonunique = (-0.121791207445, -0.061782896208, -0.002609283696, 0.054555639433);
    }
    part sample14 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 20;
        attribute Alpha : Real [*] ordered nonunique = (-4.0, 0.0, 4.0, 8.0);
        attribute CLtot : Real [*] ordered nonunique = (0.28951741692, 0.507219340623, 0.722848551935, 0.933920211592);
        attribute CDi : Real [*] ordered nonunique = (0.008719970881, 0.02728855829, 0.055647211168, 0.094718521622);
        attribute CMytot : Real [*] ordered nonunique = (-0.118980285565, -0.059790848804, -0.002054380289, 0.054037618738);
    }
    part comparison0 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 0;
        attribute comparison : String = "wake";
        attribute passesScreen : Boolean = true;
        attribute recordedDifferences : Real [*] ordered nonunique = (0.0010974820100000393, 0.000846707035000005, 0.00020432221599998857);
    }
    part comparison1 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 0;
        attribute comparison : String = "mesh";
        attribute passesScreen : Boolean = true;
        attribute recordedDifferences : Real [*] ordered nonunique = (0.01770881303500005, 0.0064258317499999995, 0.0031552284759999993);
    }
    part comparison2 {
        attribute reverseChord : Boolean = true;
        attribute beta : Integer = 0;
        attribute comparison : String = "wake";
        attribute passesScreen : Boolean = true;
        attribute recordedDifferences : Real [*] ordered nonunique = (0.001327419566000021, 0.0008567097150000008, 0.00024245977799999818);
    }
    part comparison3 {
        attribute reverseChord : Boolean = true;
        attribute beta : Integer = 0;
        attribute comparison : String = "mesh";
        attribute passesScreen : Boolean = true;
        attribute recordedDifferences : Real [*] ordered nonunique = (0.020571112351000065, 0.005307810526999995, 0.003381666471000022);
    }
    part comparison4 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 20;
        attribute comparison : String = "wake";
        attribute passesScreen : Boolean = true;
        attribute recordedDifferences : Real [*] ordered nonunique = (0.0030444152249999856, 0.0009353888770000096, 0.0007428993929999989);
    }
    part comparison5 {
        attribute reverseChord : Boolean = false;
        attribute beta : Integer = 20;
        attribute comparison : String = "mesh";
        attribute passesScreen : Boolean = true;
        attribute recordedDifferences : Real [*] ordered nonunique = (0.015921558743000053, 0.003092089885999988, 0.0028109218799999974);
    }
}
