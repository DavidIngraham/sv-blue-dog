package BlueDogEvidenceBingenPitchObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Immutable historical observations from evidence/runs/2026-10-12-bingen/coupled-pitch-diagnostic.json, SHA256 dcb6c7db114705fbc84eab27f5424206b16ff9069bce2759ecb4a8952794c4f6. Native cases evaluate these observations separately from current IC-01 inputs. No new solve, qualification or physical acceptance is asserted.*/
    attribute sourceRecord : String = "evidence/runs/2026-10-12-bingen/coupled-pitch-diagnostic.json";
    attribute sourceSha256 : String = "dcb6c7db114705fbc84eab27f5424206b16ff9069bce2759ecb4a8952794c4f6";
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
