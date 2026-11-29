package BlueDogRegressionChallengeBaseline {
    doc /* Screen the identified candidate hull parameter against C-010 using the authoritative requirement. This preliminary parameter screen does not measure the complete vessel envelope or qualify a physical vessel.*/
    requirement candidateHullParameter : GorgeChallenge::OverallLength {
        doc /* The named candidate hull-length parameter satisfies the length screen. This is not an observation of the complete vessel including appendages and does not qualify overall physical extent.*/
        metadata regression : BlueDogRegression::Case {
            purpose = "Screen the identified IC01 hull parameter against the challenge length rule.";
        }
        attribute measuredOverallLength :>> GorgeChallenge::OverallLength::measuredOverallLength = BlueDogConfigurationIC01::design.length_m * 1 [SI::m];
    }
}
