package BlueDogEvidenceSRRReplayObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Immutable historical observations from evidence/runs/2026-10-13-srr-readiness/srr-readiness.json, SHA256 107549a93890b79cd186d8cdda973233582e57f7e14a0b9f6aca4d9552fe0f9b. Native cases evaluate these observations separately from current IC-01 inputs. No new solve, qualification or physical acceptance is asserted.*/
    attribute sourceRecord : String = "evidence/runs/2026-10-13-srr-readiness/srr-readiness.json";
    attribute sourceSha256 : String = "107549a93890b79cd186d8cdda973233582e57f7e14a0b9f6aca4d9552fe0f9b";
    part record {
        attribute srrApproved : Boolean = false;
        attribute physicalQualification : Boolean = false;
    }
    part replay {
        attribute numericallyBalanced : Boolean = true;
        attribute profileSampledStaticScreensPass : Boolean = true;
        attribute qualified : Boolean = false;
    }
    part concept {
        attribute voyageEnergyMargin : Real = 0.039736604490556715;
        attribute installationVolumeMargin : Real = 0.012061643699851684;
        attribute passageHours : Real = 48.33604399677567;
        attribute departureWh : Real = 316.8;
        attribute requiredWh : Real = 312.82633955094434;
        attribute batteryVolumeM3 : Real = 0.0022;
        attribute equipmentVolumeM3 : Real = 0.007411432079597535;
        attribute availableVolumeM3 : Real = 0.009732048516596052;
    }
    part course {
        attribute gateClear : Boolean = true;
        attribute pathsClear : Boolean = true;
        attribute bothLegsUseSelectedSpan : Boolean = true;
        attribute avoidUnassessedSpans : Boolean = true;
    }
}
