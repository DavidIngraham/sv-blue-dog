package BlueDogRegressionMassBookkeeping {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Input variants for native-versus-adapter comparisons. Expected results come from fresh native execution; no engineering acceptance is asserted.*/
    analysis Inputs {
        doc /* Synthetic geometry retained from evidence/runs/2026-10-10-coupled/coupled-mass-reference.json SHA256 a5d1efdbf27c43853e5edea6a9d7db41278dc2b11f39aaac60aadf25f5b26d31. This worksheet is not the current vessel. Non-legacy cases deliberately apply current parameter and material policy to this fixed geometry.*/
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute design : Real [29] ordered nonunique = (2,0.6044368037,0.0526435889,0.1632073911,1.1782673035,5.2091181581,1,1,0.5,-0.017302668,0.1417761386,0.714819707,0.0120845842,0.1281684078,0.5,11.6735943,207.468273,0.231023582,0.80857335,0.80857335,0.6,0.4,4.8,0.4,0.02975075,0.04,0,0.1,1.8);
        out attribute geometry : Real [51] ordered nonunique = (2.3722167249610573,-1.0548524457172534e-16,-7.790205856393389e-17,0.06912604421667468,0.16115670259240944,7.518123095487175e-17,-3.9987332571634804e-17,0.06499376544119326,0.013681713776147755,0.11706080968723588,0.1234794335385049,1.5586628596598577,2.4529428413717285,-0.03459105800735806,0.029853211548496888,1.401929878762001,0.03132402735369914,-0.034619838667943006,0.034515942539447696,1.401929878761923,0.0003790151023674057,0.011340915982834864,0.01264368236860821,0.979902884145641,0.2962438611545861,1.829915003571577e-18,1.4296210965402946e-21,-0.41005344239999963,0.002639139270560166,8.96655331072932e-18,5.202907751611671e-19,-0.4100534424000002,3.749895201707385e-05,0.0031510932373556917,0.0036920348511882374,0.4041016057946249,0.0262902873769211,-1.0,-4.027309283037104e-21,-0.11672779280000001,0.00010693871801932217,-0.9999999999999997,9.57217392347472e-20,-0.11672779279999987,4.028574683108216e-06,0.0007121138720924707,0.0008343609775210312,0.1921032323370404,0.0,0.0,-0.8177350638321151);
        out attribute parameters : Real [41] ordered nonunique = BlueDogAnalysisSizing::Inputs.parameterValues;
        out attribute material : Real [10] ordered nonunique = BlueDogAnalysisSizing::Inputs.materialValues;
        out attribute legacyParameters : Real [41] ordered nonunique = (1,0.4,0.8,1,0.1,0,0.02,0.98,0.5,0.05,4.5,0.6,140,1,0.025,1,0.85,1.15,0.25,0.6,0.15,0.2,2.5,0.6,1.0,1.15,0.8,0.7,0.012,1.5e-05,1e-06,1000,1.225,7800,9.80665,1.5,15,0.6,0,0,0);
        out attribute sourceArchiveSha256 : String = "a5d1efdbf27c43853e5edea6a9d7db41278dc2b11f39aaac60aadf25f5b26d31";
    }
    analysis legacyReference {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant legacyReference: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute design : Real [29] ordered nonunique = Inputs.design;
        out attribute parameters : Real [41] ordered nonunique = Inputs.legacyParameters;
        out attribute material : Real [10] ordered nonunique = Inputs.material;
        out attribute geometry : Real [51] ordered nonunique = Inputs.geometry;
        out attribute actual : Real [21] ordered nonunique = MechanicsMassCalculations::MassProperties(design,parameters,material,geometry);
    }
    analysis removeElevatedEquipment {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant removeElevatedEquipment: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute design : Real [29] ordered nonunique = Inputs.design;
        out attribute parameters : Real [41] ordered nonunique = (Inputs.parameters#(1),Inputs.parameters#(2),Inputs.parameters#(3),Inputs.parameters#(4),Inputs.parameters#(5),Inputs.parameters#(6),Inputs.parameters#(7),Inputs.parameters#(8),Inputs.parameters#(9),Inputs.parameters#(10),Inputs.parameters#(11),Inputs.parameters#(12),Inputs.parameters#(13),Inputs.parameters#(14),Inputs.parameters#(15),Inputs.parameters#(16),Inputs.parameters#(17),Inputs.parameters#(18),Inputs.parameters#(19),Inputs.parameters#(20),Inputs.parameters#(21),Inputs.parameters#(22),Inputs.parameters#(23),Inputs.parameters#(24),Inputs.parameters#(25),Inputs.parameters#(26),Inputs.parameters#(27),Inputs.parameters#(28),Inputs.parameters#(29),Inputs.parameters#(30),Inputs.parameters#(31),Inputs.parameters#(32),Inputs.parameters#(33),Inputs.parameters#(34),Inputs.parameters#(35),Inputs.parameters#(36),Inputs.parameters#(37),Inputs.parameters#(38),0,Inputs.parameters#(40),Inputs.parameters#(41));
        out attribute material : Real [10] ordered nonunique = Inputs.material;
        out attribute geometry : Real [51] ordered nonunique = Inputs.geometry;
        out attribute actual : Real [21] ordered nonunique = MechanicsMassCalculations::MassProperties(design,parameters,material,geometry);
    }
    analysis relocateElevatedEquipment {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant relocateElevatedEquipment: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute design : Real [29] ordered nonunique = Inputs.design;
        out attribute parameters : Real [41] ordered nonunique = (Inputs.parameters#(1),Inputs.parameters#(2),Inputs.parameters#(3),Inputs.parameters#(4),Inputs.parameters#(5),Inputs.parameters#(6),Inputs.parameters#(7),Inputs.parameters#(8),Inputs.parameters#(9),Inputs.parameters#(10),Inputs.parameters#(11),Inputs.parameters#(12),Inputs.parameters#(13),Inputs.parameters#(14),Inputs.parameters#(15),Inputs.parameters#(16),Inputs.parameters#(17),Inputs.parameters#(18),Inputs.parameters#(19),Inputs.parameters#(20),Inputs.parameters#(21),Inputs.parameters#(22),Inputs.parameters#(23),Inputs.parameters#(24),Inputs.parameters#(25),Inputs.parameters#(26),Inputs.parameters#(27),Inputs.parameters#(28),Inputs.parameters#(29),Inputs.parameters#(30),Inputs.parameters#(31),Inputs.parameters#(32),Inputs.parameters#(33),Inputs.parameters#(34),Inputs.parameters#(35),Inputs.parameters#(36),Inputs.parameters#(37),Inputs.parameters#(38),Inputs.parameters#(39),Inputs.parameters#(40)+0.2,Inputs.parameters#(41)+0.4);
        out attribute material : Real [10] ordered nonunique = Inputs.material;
        out attribute geometry : Real [51] ordered nonunique = Inputs.geometry;
        out attribute actual : Real [21] ordered nonunique = MechanicsMassCalculations::MassProperties(design,parameters,material,geometry);
    }
    analysis ballastIncrement {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant ballastIncrement: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute design : Real [29] ordered nonunique = (Inputs.design#(1),Inputs.design#(2),Inputs.design#(3),Inputs.design#(4),Inputs.design#(5),Inputs.design#(6),Inputs.design#(7),Inputs.design#(8),Inputs.design#(9),Inputs.design#(10),Inputs.design#(11),Inputs.design#(12),Inputs.design#(13),Inputs.design#(14),Inputs.design#(15),Inputs.design#(16)+1,Inputs.design#(17),Inputs.design#(18),Inputs.design#(19),Inputs.design#(20),Inputs.design#(21),Inputs.design#(22),Inputs.design#(23),Inputs.design#(24),Inputs.design#(25),Inputs.design#(26),Inputs.design#(27),Inputs.design#(28),Inputs.design#(29));
        out attribute parameters : Real [41] ordered nonunique = Inputs.parameters;
        out attribute material : Real [10] ordered nonunique = Inputs.material;
        out attribute geometry : Real [51] ordered nonunique = Inputs.geometry;
        out attribute actual : Real [21] ordered nonunique = MechanicsMassCalculations::MassProperties(design,parameters,material,geometry);
    }
    analysis wingGlassIncrement {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant wingGlassIncrement: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute design : Real [29] ordered nonunique = (Inputs.design#(1),Inputs.design#(2),Inputs.design#(3),Inputs.design#(4),Inputs.design#(5),Inputs.design#(6),Inputs.design#(7),Inputs.design#(8),Inputs.design#(9),Inputs.design#(10),Inputs.design#(11),Inputs.design#(12),Inputs.design#(13),Inputs.design#(14),Inputs.design#(15),Inputs.design#(16),Inputs.design#(17),Inputs.design#(18),Inputs.design#(19),Inputs.design#(20),Inputs.design#(21),Inputs.design#(22)+0.1,Inputs.design#(23),Inputs.design#(24),Inputs.design#(25),Inputs.design#(26),Inputs.design#(27),Inputs.design#(28),Inputs.design#(29));
        out attribute parameters : Real [41] ordered nonunique = Inputs.parameters;
        out attribute material : Real [10] ordered nonunique = Inputs.material;
        out attribute geometry : Real [51] ordered nonunique = Inputs.geometry;
        out attribute actual : Real [21] ordered nonunique = MechanicsMassCalculations::MassProperties(design,parameters,material,geometry);
    }
    analysis batteryIncrement {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant batteryIncrement: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute design : Real [29] ordered nonunique = (Inputs.design#(1),Inputs.design#(2),Inputs.design#(3),Inputs.design#(4),Inputs.design#(5),Inputs.design#(6),Inputs.design#(7),Inputs.design#(8),Inputs.design#(9),Inputs.design#(10),Inputs.design#(11),Inputs.design#(12),Inputs.design#(13),Inputs.design#(14),Inputs.design#(15),Inputs.design#(16),Inputs.design#(17)+Inputs.parameters#(13),Inputs.design#(18),Inputs.design#(19),Inputs.design#(20),Inputs.design#(21),Inputs.design#(22),Inputs.design#(23),Inputs.design#(24),Inputs.design#(25),Inputs.design#(26),Inputs.design#(27),Inputs.design#(28),Inputs.design#(29));
        out attribute parameters : Real [41] ordered nonunique = Inputs.parameters;
        out attribute material : Real [10] ordered nonunique = Inputs.material;
        out attribute geometry : Real [51] ordered nonunique = Inputs.geometry;
        out attribute actual : Real [21] ordered nonunique = MechanicsMassCalculations::MassProperties(design,parameters,material,geometry);
    }
    analysis totalMassAccounting {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant totalMassAccounting: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute design : Real [29] ordered nonunique = Inputs.design;
        out attribute parameters : Real [41] ordered nonunique = Inputs.parameters;
        out attribute material : Real [10] ordered nonunique = Inputs.material;
        out attribute geometry : Real [51] ordered nonunique = Inputs.geometry;
        out attribute actual : Real [21] ordered nonunique = MechanicsMassCalculations::MassProperties(design,parameters,material,geometry);
    }
}
