package BlueDogCurrentExecution {
    doc /* Execute current configured engineering objectives directly. These
     * annotations select production analyses; they contain no copies of design
     * values, decision outcomes or acceptance equations. The sail-trade objective
     * checks criterion ordering and evidence-vector completeness, not rig
     * qualification or evidence acceptance. */
    metadata revisedAppendages : BlueDogRegression::Case
        about BlueDogAnalysisAppendages::ic02 {
        purpose = "Execute the existing strict appendage geometry objective for the separate IC-02 candidate; this does not establish physical qualification.";
    }
    metadata tailCriteria : BlueDogRegression::Case
        about BlueDogAnalysisSailTrade::tailAssessment {
        purpose = "Execute the model-owned criterion consistency objective for the tail-controlled wing contender.";
    }
    metadata camberCriteria : BlueDogRegression::Case
        about BlueDogAnalysisSailTrade::camberAssessment {
        purpose = "Execute the model-owned criterion consistency objective for the directly rotated wing contender.";
    }
    metadata softCriteria : BlueDogRegression::Case
        about BlueDogAnalysisSailTrade::softAssessment {
        purpose = "Execute the model-owned criterion consistency objective for the soft-sail contender.";
    }
}
