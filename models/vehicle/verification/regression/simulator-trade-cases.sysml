package BlueDogRegressionSimulatorTrade {
    private import ScalarValues::*;
    private import BlueDogAnalysisSimulatorTrade::*;
    doc /* Model-regression checks of trade arithmetic and admission. These are
     * synthetic trade fixtures, not measured architecture scores or simulator
     * qualification evidence. Physical and rendering implementation is absent. */
    part verifiedFixture : Candidate {
        attribute :>> label = "Synthetic demonstrated candidate";
        attribute :>> architecture = "Fixture only";
        attribute :>> ownerDirectionCompatible = true;
        attribute :>> directionReason = "Fixture only";
        attribute :>> supportingEvidence = "Synthetic";
        attribute :>> uncertainty = "No physical meaning";
        attribute :>> gates = (Evidence::passed,Evidence::passed,Evidence::passed,Evidence::passed,Evidence::passed,Evidence::passed);
        attribute :>> lower [15] ordered nonunique = (2,2,2,2,2,2,2,2,2,2,2,2,2,2,2);
        attribute :>> upper [15] ordered nonunique = (2,2,2,2,2,2,2,2,2,2,2,2,2,2,2);
    }
    part failedFixture : Candidate {
        attribute :>> label = "Synthetic failed hard gate";
        attribute :>> architecture = "Fixture only";
        attribute :>> ownerDirectionCompatible = true;
        attribute :>> directionReason = "Fixture only";
        attribute :>> supportingEvidence = "Synthetic";
        attribute :>> uncertainty = "No physical meaning";
        attribute :>> gates = (Evidence::passed,Evidence::failed,Evidence::passed,Evidence::passed,Evidence::passed,Evidence::passed);
        attribute :>> lower [15] ordered nonunique = (4,4,4,4,4,4,4,4,4,4,4,4,4,4,4);
        attribute :>> upper [15] ordered nonunique = (4,4,4,4,4,4,4,4,4,4,4,4,4,4,4);
    }
    analysis unknownCannotSelect {
        metadata regression : BlueDogRegression::Case { purpose = "Missing hard-gate evidence and full score uncertainty cannot select a renderer."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        analysis actual : Assessment { subject :>> candidate = hybrid; }
        objective expected {
            require constraint { actual.inputsValid and not actual.eligibleForSelection }
            require constraint { actual.combinedLower == 0 and actual.combinedUpper == 4 }
            require constraint { not actual.knownGateFailure and not actual.gatesDemonstrated }
        }
    }
    analysis hardGateVeto {
        metadata regression : BlueDogRegression::Case { purpose = "Maximum soft scores cannot compensate for a failed hard constraint."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        analysis actual : Assessment { subject :>> candidate = failedFixture; }
        objective expected {
            require constraint { actual.inputsValid and actual.knownGateFailure and not actual.eligibleForSelection }
            require constraint { actual.combinedLower == 4 and actual.combinedUpper == 4 }
        }
    }
    analysis controlsEndpoint {
        metadata regression : BlueDogRegression::Case { purpose = "The controls-only weight endpoint preserves a constant evidence score."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        analysis actual : Assessment { subject :>> candidate = verifiedFixture; in attribute :>> perceptionFraction = 0; }
        objective expected { require constraint { actual.eligibleForSelection and actual.combinedLower == 2 and actual.combinedUpper == 2 } }
    }
    analysis perceptionEndpoint {
        metadata regression : BlueDogRegression::Case { purpose = "The perception-only weight endpoint preserves a constant evidence score."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        analysis actual : Assessment { subject :>> candidate = verifiedFixture; in attribute :>> perceptionFraction = 1; }
        objective expected { require constraint { actual.eligibleForSelection and actual.combinedLower == 2 and actual.combinedUpper == 2 } }
    }
    analysis invalidWeight {
        metadata regression : BlueDogRegression::Case { purpose = "An out-of-range controls/perception mixture is rejected rather than ranked."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        analysis actual : Assessment { subject :>> candidate = verifiedFixture; in attribute :>> perceptionFraction = 1.01; }
        objective expected { require constraint { not actual.inputsValid and not actual.eligibleForSelection } }
    }
    analysis ownerDirectionVeto {
        metadata regression : BlueDogRegression::Case { purpose = "The browser alternative cannot silently replace the retained language ownership."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        analysis actual : Assessment { subject :>> candidate = browser; }
        objective expected { require constraint { actual.inputsValid and not actual.eligibleForSelection and not browser.ownerDirectionCompatible } }
    }
    analysis sensitivity : Assessment {
        subject :>> candidate = hybrid;
        metadata regression : BlueDogRegression::Case { purpose = "Unknown benefit bounds cannot produce a ranking when any criterion weight is halved or doubled and normalized."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute :>> perturbedCriterion default = 1;
        objective expected {
            require constraint { inputsValid and not eligibleForSelection }
            require constraint { combinedLower == 0 and combinedUpper == 4 }
        }
    }
}
