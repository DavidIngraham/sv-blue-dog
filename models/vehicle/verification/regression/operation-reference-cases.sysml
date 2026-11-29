package BlueDogRegressionOperationReferences {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis Inputs {
        doc /* Synthetic original operation worksheet. Preserves the 2026-10-10 configuration with zero elevated-equipment additions, not the current boat. Archive SHA256 a2aed1ad4a891cdd14d26473c156a40ef251810935c1d0739d082cbbaa6875dc*/
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute design : Real [29] ordered nonunique = (2,0.6044368037,0.0526435889,0.1632073911,1.1782673035,5.2091181581,1,1,0.5,-0.017302668,0.1417761386,0.714819707,0.0120845842,0.1281684078,0.5,11.6735943,207.468273,0.231023582,0.80857335,0.80857335,0.6,0.4,4.8,0.4,0.02975075,0.04,0,0.1,1.8);
        out attribute parameters : Real [41] ordered nonunique = (1,0.4,0.8,1,0.1,0,0.02,0.98,0.5,0.05,4.5,0.6,140,1,0.025,1,0.85,1.15,0.25,0.6,0.15,0.2,2.5,0.6,1.0,1.15,0.8,0.7,0.012,1.5e-05,1e-06,1000,1.225,7800,9.80665,1.5,15,0.6,0,0,0);
        out attribute environment : Real [73] ordered nonunique = (9.80665,1.225,1000,7800,1.5e-05,1e-06,0.55,0.65,1.2,1.0,8.0,2.5,2.0,140,0.08,0.15,0.08,0.75,0.7,0.025,0.012,1.0,0.8,12,12,0.8,0.42,0.02,0.02,0.35,1.15,0.65,60000,30000,30,1.5,0.5,0.5,5,1000,0.2,0.85,0.6,0.9,0.9,0.8,0.9,0.5,1.5,0.02,18,6,4.5,0.2,0.35,0.5,0.25,0.6,0.02,0.05,0.8,0.95,1.5,100000,6,0.5,72,15,2.0,0.6,0.001,0.0001,49.2);
        out attribute operatingState : Real [9] ordered nonunique = (5,1,1,2,0,0,0,0,0);
        out attribute aero : Real [3] ordered nonunique = (0.6,0.02,-0.07);
        out attribute mass : Real [21] ordered nonunique = (32.271775524339354,7.361832573736306,4.505333068448055,3.1220038750413304,0.04247630239937877,1.4819162357142859,0.462047164,0.3212860025,0.2012860025,3.1,-0.01272776736243792,0.004282642308211692,-0.12617736935911975,0.004937935789569733,0.002823939079211448,0.0019339756074109938,2.569081778120018e-05,0.0007437686939182453,0.0004958457959454969,0.005950149551345962,0.0004958457959454969);
        out attribute hydro : Real [12] ordered nonunique = (0,0,1,2,0.6,0.15,0.071973,0.85,1.05,1.1,0.55,0.727);
        out attribute sourceArchiveSha256 : String = "a2aed1ad4a891cdd14d26473c156a40ef251810935c1d0739d082cbbaa6875dc";
    }
}
