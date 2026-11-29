package BlueDogAnalysisAppendages {
    private import ScalarValues::*;
    doc /* Named assessment of the current rectangular underwater-foil geometry
     * screen. This evaluates model applicability and rigid geometry, not physical
     * qualification, joint strength, deformation or debris clearance. */
    analysis def GeometryAssessment {
        subject design : MarineDesign::Design;
        attribute margins : Real [5] ordered nonunique =
            MarineAppendagesCalculations::GeometryMargins(
                MarineDesign::DesignVector(design),
                BlueDogAnalysisSizing::Credibility::policy.minimumUnderwaterAspectRatio,
                BlueDogAnalysisSizing::Credibility::policy.appendageClearanceM);
        out attribute keelAspectMargin : Real = margins#(1);
        out attribute rudderAspectMargin : Real = margins#(2);
        out attribute keelHullFitMargin : Real = margins#(3);
        out attribute rudderPlacementMargin : Real = margins#(4);
        out attribute sweptClearanceMargin : Real = margins#(5);
        out attribute keelAspectValid : Boolean = keelAspectMargin >= 0;
        out attribute rudderAspectValid : Boolean = rudderAspectMargin >= 0;
        out attribute keelFitsHull : Boolean = keelHullFitMargin >= 0;
        out attribute rudderWithinTransom : Boolean = rudderPlacementMargin >= 0;
        out attribute sweepsClear : Boolean = sweptClearanceMargin >= 0;
        return geometryFeasible : Boolean = keelAspectValid and rudderAspectValid
            and keelFitsHull and rudderWithinTransom and sweepsClear;
        objective planformScreen {
            require constraint keelAspect { keelAspectValid }
            require constraint rudderAspect { rudderAspectValid }
            require constraint hullFit { keelFitsHull }
            require constraint stockPlacement { rudderWithinTransom }
            require constraint steeringClearance { sweepsClear }
        }
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Geometry;
    }
    analysis ic01 : GeometryAssessment {
        subject :>> design = BlueDogConfigurationIC01::design;
        metadata scenarioUse : BlueDogAnalysisAnalysisCredibility::Geometry;
    }
    analysis ic02 : GeometryAssessment {
        subject :>> design = BlueDogConfigurationIC02::design;
        metadata scenarioUse : BlueDogAnalysisAnalysisCredibility::Geometry;
    }
}
