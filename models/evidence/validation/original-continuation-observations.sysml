package BlueDogEvidenceOriginalContinuationObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Immutable historical observations from evidence/runs/2026-10-12-continuation/sizing-continuation.json, SHA256 a2bbd06f9d5d0c65e7e4e5588350553d37e77b219776f62b9b7ebc59587cb787. Native cases evaluate these observations separately from current IC-01 inputs. No new solve, qualification or physical acceptance is asserted.*/
    attribute sourceRecord : String = "evidence/runs/2026-10-12-continuation/sizing-continuation.json";
    attribute sourceSha256 : String = "a2bbd06f9d5d0c65e7e4e5588350553d37e77b219776f62b9b7ebc59587cb787";
    part record {
        attribute qualified : Boolean = false;
        attribute completed : Boolean = true;
        attribute targetReached : Boolean = true;
        attribute smallestFeasibleLengthM : Real = 1.2;
        attribute smallestFeasibleZ : Real [*] ordered nonunique = (0.12499999999999997, 0.23440000000032332, 0.07273585985709337, 0.09881763404531892, 0.1616792737879886, 0.015193913820743896, 0.6746000320485857, 0.4236411157265062, 0.5150944666652496, 0.5374960523912998, 0.15814990703325177, 0.4192052735952875, 0.44642541838996885, 8.096749071636148e-18, 0.6660131542109805, 0.6519412713677464, 0.0, 0.07440275923376297, 0.1298927436400742, 0.22048684155871362, 0.07193043249481007, 3.24064293576159e-17, 0.4958317078469083, 0.008550101954529463, 0.06122766514801184, 0.37509074852869206, 0.0050000000000001155, 0.05333455791595296, 0.5466427151983588, 0.20459635668711784, 0.4108670457931815, 0.8306427458218161, 0.6048135917787543, 0.4482511210789559, 0.7152455338903878, 0.20975394054573893, 0.4452103735868034, 0.8294439126915808, 0.5943413550581343, 0.4746161102561153, 0.6983187948398412, 0.21004689193519413, 0.8250097657214884, 1.0, 0.46268462001331784, 0.5504153848643909, 0.4407625727460773, 0.21041816730111704, 0.80446730568428, 1.0, 0.46421678263085, 0.5572762355823483, 0.44013851801245346, 0.269929764925126, 0.4182575269108764, 0.6692066234542201, 0.6326212865840098, 0.6510676882400399, 0.9999999999999999, 0.2506388128141406, 0.33552959172714086, 0.6901345243551505, 0.6532152646718837, 0.6633379788115344, 1.0, 0.3020161966672693, 0.7907421897931324, 1.0, 0.4463862373021695, 0.572514679867562, 0.29734164555762405, 0.29552978696341875, 0.8089458414722653, 1.0, 0.4423201469214572, 0.5928614877059025, 0.28774471818123537);
        attribute stageNames : String [*] ordered nonunique = ("stage0", "stage1", "stage2", "stage3", "stage4");
    }
    part stage0 {
        attribute lengthM : Real = 2.0;
        attribute feasible : Boolean = true;
        attribute maxEquilibriumResidual : Real = 7.145127156604758e-10;
        attribute minimumMargin : Real = -6.144964537213582e-10;
    }
    part stage1 {
        attribute lengthM : Real = 1.8;
        attribute feasible : Boolean = true;
        attribute maxEquilibriumResidual : Real = 1.7880595226671403e-09;
        attribute minimumMargin : Real = -2.4811729580631603e-10;
    }
    part stage2 {
        attribute lengthM : Real = 1.6;
        attribute feasible : Boolean = true;
        attribute maxEquilibriumResidual : Real = 4.353140070634254e-11;
        attribute minimumMargin : Real = -1.2223466683281003e-10;
    }
    part stage3 {
        attribute lengthM : Real = 1.4;
        attribute feasible : Boolean = true;
        attribute maxEquilibriumResidual : Real = 2.0398403360033512e-05;
        attribute minimumMargin : Real = -1.2719669004734868e-06;
    }
    part stage4 {
        attribute lengthM : Real = 1.2;
        attribute feasible : Boolean = true;
        attribute maxEquilibriumResidual : Real = 5.669689494665064e-05;
        attribute minimumMargin : Real = -4.6576547404919566e-05;
    }
}
