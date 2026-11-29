package BlueDogEvidenceBaselinePitchObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Immutable historical observations from evidence/runs/2026-10-10-coupled/coupled-pitch-diagnostic.json, SHA256 3c51ecad9016675fb4ce628e5fd674479433a41b9e47e8aefcdb30267a1b09e4. Native cases evaluate these observations separately from current IC-01 inputs. No new solve, qualification or physical acceptance is asserted.*/
    attribute sourceRecord : String = "evidence/runs/2026-10-10-coupled/coupled-pitch-diagnostic.json";
    attribute sourceSha256 : String = "3c51ecad9016675fb4ce628e5fd674479433a41b9e47e8aefcdb30267a1b09e4";
    part record {
        attribute qualified : Boolean = false;
        attribute pitchRange : Integer [*] ordered nonunique = (-180, 180);
        attribute caseIndices : Real [*] ordered nonunique = ();
        attribute diagnosticDensities : Real [*] ordered nonunique = ();
        attribute diagnosticTrims : Real [*] ordered nonunique = ();
        attribute diagnosticHeels : Real [*] ordered nonunique = ();
        attribute diagnosticStates : String [*] ordered nonunique = ();
    }
}
