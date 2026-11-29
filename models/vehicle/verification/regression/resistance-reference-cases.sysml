package BlueDogRegressionResistanceReferences {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis Inputs {
        doc /* Synthetic resistance worksheet, not current hull design or physical qualification. Original reference: evidence/runs/2026-10-10-coupled/hull-resistance-audit.json SHA256 e843e6d62322ba08a0505992e93977fe3e80ba90bd6a8244662fe05a55039c06*/
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute hull : Real [9] ordered nonunique = (2,0.6,0.15,0.071973,0.85,1.05,1.1,0.55,0.727);
        out attribute density : Real = 1000;
        out attribute gravity : Real = 9.80665;
        out attribute speeds : Real [5] ordered nonunique = (0.15,0.4,0.425,0.6,0.65)->ControlFunctions::collect { in fn : Real; fn * (gravity * hull#(1))**0.5 };
        out attribute broadBeamM : Real = 1.7;
        out attribute highPrismaticCoefficient : Real = 0.67;
    }
}
