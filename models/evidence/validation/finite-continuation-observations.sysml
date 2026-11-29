package BlueDogEvidenceFiniteContinuationObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Immutable historical observations from evidence/runs/2026-10-12-finite-passage/sizing-continuation.json, SHA256 3e6e9ab8b711d4685297d7dbc2e2a2e696c5294d3163c9f95db7e87275353d2c. Native cases evaluate these observations separately from current IC-01 inputs. No new solve, qualification or physical acceptance is asserted.*/
    attribute sourceRecord : String = "evidence/runs/2026-10-12-finite-passage/sizing-continuation.json";
    attribute sourceSha256 : String = "3e6e9ab8b711d4685297d7dbc2e2a2e696c5294d3163c9f95db7e87275353d2c";
    part record {
        attribute qualified : Boolean = false;
        attribute completed : Boolean = false;
        attribute smallestFeasibleLengthM : Real = 1.4;
        attribute smallestFeasibleZ : Real [*] ordered nonunique = (0.18749999999999994, 0.30679999999973084, 0.20805194062080543, 0.06409536067357077, 0.27006016368715635, 0.042951278866885816, 0.6269456057834304, 0.44646310433154607, 0.5202712240403158, 0.4706422014717047, 0.2397118875054728, 0.5409604998817505, 0.10903598624540786, 0.28692313789526047, 0.625, 0.8251624749121839, 0.30823470559265065, 0.1612953960235803, 0.17257642425318137, 0.06748455649928035, 0.08302011008593038, 0.0, 0.587396090249836, 0.2903801523076862, 0.07072586452278166, 0.25056338183098176, 0.0050000000000001155, 0.05078751856893268, 0.8071152832027766, 0.22039829511051715, 0.4039999505283344, 0.847941545511192, 0.5931526913232474, 0.4936934562183537, 0.7291678745369201, 0.22633497593814586, 0.442163732122254, 0.8354897824288495, 0.5813998516462632, 0.5079359835047804, 0.7084249405310826, 0.22850248087960753, 0.7893235152150377, 1.0, 0.47311033123486906, 0.4989383796804111, 0.44561738567822645, 0.22850633865282077, 0.7729791897426437, 1.0, 0.47352211808951317, 0.5037399410603276, 0.4414868623357986, 0.2554210778889673, 0.33016465244647203, 0.6930945899709062, 0.6484697540602575, 0.5669640056322424, 1.0, 0.24518266106962674, 0.27745096099542316, 0.732234296100212, 0.6618234872685166, 0.5710827624519713, 1.0, 0.28004510479148786, 0.8390370553176184, 0.9454688254457518, 0.4367636820240964, 0.5091197620814506, 0.27237975544280135, 0.2782634772104712, 0.8307972406616796, 0.9272705880957436, 0.4362716131639488, 0.5222317528850069, 0.2753921090156813);
        attribute stageNames : String [*] ordered nonunique = ("stage0", "stage1", "stage2", "stage3");
    }
    part stage0 {
        attribute lengthM : Real = 2.0;
        attribute feasible : Boolean = true;
        attribute maxEquilibriumResidual : Real = 4.182576190459031e-06;
        attribute minimumMargin : Real = -1.1025578690260218e-05;
    }
    part stage1 {
        attribute lengthM : Real = 1.8;
        attribute feasible : Boolean = true;
        attribute maxEquilibriumResidual : Real = 7.595253901313548e-05;
        attribute minimumMargin : Real = -1.2385637890588442e-05;
    }
    part stage2 {
        attribute lengthM : Real = 1.6;
        attribute feasible : Boolean = true;
        attribute maxEquilibriumResidual : Real = 1.282076064796911e-05;
        attribute minimumMargin : Real = -5.497405316079451e-05;
    }
    part stage3 {
        attribute lengthM : Real = 1.4;
        attribute feasible : Boolean = true;
        attribute maxEquilibriumResidual : Real = 8.609802684258482e-05;
        attribute minimumMargin : Real = -3.352359621455747e-06;
    }
}
