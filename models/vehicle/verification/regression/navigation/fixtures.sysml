package BlueDogRegressionNavigationFixtures {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis def Assess specializes InlandNavigationExperiment::Assess {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandNavigationExperiment::Assess::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandNavigationExperiment::Assess";
        in attribute inlandProfile :>> InlandNavigationExperiment::Assess::inlandProfile default = InlandNavigationExperiment::Truth::yes;
        in attribute inSight :>> InlandNavigationExperiment::Assess::inSight default = InlandNavigationExperiment::Truth::yes;
        in attribute restrictedVisibility :>> InlandNavigationExperiment::Assess::restrictedVisibility default = InlandNavigationExperiment::Truth::no;
        in attribute riskOfCollision :>> InlandNavigationExperiment::Assess::riskOfCollision default = InlandNavigationExperiment::Truth::yes;
        in attribute ownKind :>> InlandNavigationExperiment::Assess::ownKind default = InlandNavigationExperiment::VesselKind::sailing;
        in attribute otherKind :>> InlandNavigationExperiment::Assess::otherKind default = InlandNavigationExperiment::VesselKind::sailing;
        in attribute ownExceptionalStatus :>> InlandNavigationExperiment::Assess::ownExceptionalStatus default = InlandNavigationExperiment::Truth::no;
        in attribute otherExceptionalStatus :>> InlandNavigationExperiment::Assess::otherExceptionalStatus default = InlandNavigationExperiment::Truth::no;
        in attribute unmodeledSpecialCircumstances :>> InlandNavigationExperiment::Assess::unmodeledSpecialCircumstances default = InlandNavigationExperiment::Truth::no;
        in attribute observationsAdequate :>> InlandNavigationExperiment::Assess::observationsAdequate default = InlandNavigationExperiment::Truth::yes;
        in attribute lookoutAdequate :>> InlandNavigationExperiment::Assess::lookoutAdequate default = InlandNavigationExperiment::Truth::yes;
        in attribute safeSpeedSupported :>> InlandNavigationExperiment::Assess::safeSpeedSupported default = InlandNavigationExperiment::Truth::yes;
        in attribute ownTack :>> InlandNavigationExperiment::Assess::ownTack default = InlandNavigationExperiment::Tack::portTack;
        in attribute otherTack :>> InlandNavigationExperiment::Assess::otherTack default = InlandNavigationExperiment::Tack::starboardTack;
        in attribute windward :>> InlandNavigationExperiment::Assess::windward default = InlandNavigationExperiment::Windward::unresolved;
        in attribute ownComingUp :>> InlandNavigationExperiment::Assess::ownComingUp default = InlandNavigationExperiment::Truth::no;
        in attribute otherComingUp :>> InlandNavigationExperiment::Assess::otherComingUp default = InlandNavigationExperiment::Truth::no;
        in attribute ownBearingLowDeg :>> InlandNavigationExperiment::Assess::ownBearingLowDeg default = 0;
        in attribute ownBearingHighDeg :>> InlandNavigationExperiment::Assess::ownBearingHighDeg default = 0;
        in attribute otherBearingLowDeg :>> InlandNavigationExperiment::Assess::otherBearingLowDeg default = 0;
        in attribute otherBearingHighDeg :>> InlandNavigationExperiment::Assess::otherBearingHighDeg default = 0;
        in attribute declaredOwnOvertakingDoubt :>> InlandNavigationExperiment::Assess::declaredOwnOvertakingDoubt default = InlandNavigationExperiment::Truth::no;
        in attribute previousMemory :>> InlandNavigationExperiment::Assess::previousMemory default = InlandNavigationExperiment::OvertakingMemory::clear;
        in attribute pastAndClear :>> InlandNavigationExperiment::Assess::pastAndClear default = InlandNavigationExperiment::Truth::no;
        in attribute otherActionAppropriate :>> InlandNavigationExperiment::Assess::otherActionAppropriate default = InlandNavigationExperiment::Truth::yes;
        in attribute giveWayAloneSufficient :>> InlandNavigationExperiment::Assess::giveWayAloneSufficient default = InlandNavigationExperiment::Truth::yes;
        in attribute ownAvoidanceFeasible :>> InlandNavigationExperiment::Assess::ownAvoidanceFeasible default = InlandNavigationExperiment::Truth::yes;
        in attribute immediateDanger :>> InlandNavigationExperiment::Assess::immediateDanger default = InlandNavigationExperiment::Truth::no;
        in attribute channelContext :>> InlandNavigationExperiment::Assess::channelContext default = InlandNavigationExperiment::Truth::no;
        in attribute otherConfinedToChannel :>> InlandNavigationExperiment::Assess::otherConfinedToChannel default = InlandNavigationExperiment::Truth::no;
        in attribute ownLengthM :>> InlandNavigationExperiment::Assess::ownLengthM default = 1.2;
        in attribute crossingChannel :>> InlandNavigationExperiment::Assess::crossingChannel default = InlandNavigationExperiment::Truth::no;
        in attribute crossingWouldImpede :>> InlandNavigationExperiment::Assess::crossingWouldImpede default = InlandNavigationExperiment::Truth::no;
        in attribute proceedingAlongChannel :>> InlandNavigationExperiment::Assess::proceedingAlongChannel default = InlandNavigationExperiment::Truth::no;
        in attribute channelPlanSupported :>> InlandNavigationExperiment::Assess::channelPlanSupported default = InlandNavigationExperiment::Truth::unknown;
        out attribute inputBoundsValid :>> InlandNavigationExperiment::Assess::inputBoundsValid;
        out attribute clearanceConflict :>> InlandNavigationExperiment::Assess::clearanceConflict;
        out attribute riskDeemedPresent :>> InlandNavigationExperiment::Assess::riskDeemedPresent;
        out attribute ownOvertakingConfirmed :>> InlandNavigationExperiment::Assess::ownOvertakingConfirmed;
        out attribute ownOvertakingPresumed :>> InlandNavigationExperiment::Assess::ownOvertakingPresumed;
        out attribute otherOvertakingConfirmed :>> InlandNavigationExperiment::Assess::otherOvertakingConfirmed;
        out attribute otherOvertakingUncertain :>> InlandNavigationExperiment::Assess::otherOvertakingUncertain;
        out attribute ownDutyCandidate :>> InlandNavigationExperiment::Assess::ownDutyCandidate;
        out attribute otherDutyCandidate :>> InlandNavigationExperiment::Assess::otherDutyCandidate;
        out attribute pairwiseScopeSupported :>> InlandNavigationExperiment::Assess::pairwiseScopeSupported;
        out attribute nextMemory :>> InlandNavigationExperiment::Assess::nextMemory;
        out attribute sailingRole :>> InlandNavigationExperiment::Assess::sailingRole;
        out attribute role :>> InlandNavigationExperiment::Assess::role;
        out attribute ruleBasis :>> InlandNavigationExperiment::Assess::ruleBasis;
        out attribute response :>> InlandNavigationExperiment::Assess::response;
        out attribute nonImpedimentDuty :>> InlandNavigationExperiment::Assess::nonImpedimentDuty;
        out attribute crossingProhibited :>> InlandNavigationExperiment::Assess::crossingProhibited;
        out attribute starboardEdgeDuty :>> InlandNavigationExperiment::Assess::starboardEdgeDuty;
        out attribute channelObligationsSupported :>> InlandNavigationExperiment::Assess::channelObligationsSupported;
        out attribute rule19AssessmentNeeded :>> InlandNavigationExperiment::Assess::rule19AssessmentNeeded;
        out attribute selectionSupported :>> InlandNavigationExperiment::Assess::selectionSupported;
        out attribute emergencyReviewRequired :>> InlandNavigationExperiment::Assess::emergencyReviewRequired;
        out attribute escalationAssessmentComplete :>> InlandNavigationExperiment::Assess::escalationAssessmentComplete;
        out attribute completeComplianceEstablished :>> InlandNavigationExperiment::Assess::completeComplianceEstablished;
        in attribute clearanceEvidenceAdequate :>> InlandNavigationExperiment::Assess::clearanceEvidenceAdequate default = InlandNavigationExperiment::Truth::yes;
        in attribute powerEncounter :>> InlandNavigationExperiment::Assess::powerEncounter default = InlandNavigationExperiment::PowerEncounter::none;
        in attribute targetSide :>> InlandNavigationExperiment::Assess::targetSide default = InlandNavigationExperiment::TargetSide::unresolved;
        in attribute headOnDoubt :>> InlandNavigationExperiment::Assess::headOnDoubt default = InlandNavigationExperiment::Truth::no;
        in attribute passageAgreement :>> InlandNavigationExperiment::Assess::passageAgreement default = InlandNavigationExperiment::PassageAgreement::none;
        in attribute specialRiverRulesApply :>> InlandNavigationExperiment::Assess::specialRiverRulesApply default = InlandNavigationExperiment::Truth::no;
        in attribute ownRiverMotion :>> InlandNavigationExperiment::Assess::ownRiverMotion default = InlandNavigationExperiment::RiverMotion::other;
        in attribute otherRiverMotion :>> InlandNavigationExperiment::Assess::otherRiverMotion default = InlandNavigationExperiment::RiverMotion::other;
        in attribute downboundFollowingCurrent :>> InlandNavigationExperiment::Assess::downboundFollowingCurrent default = InlandNavigationExperiment::Truth::no;
        in attribute ownUnderway :>> InlandNavigationExperiment::Assess::ownUnderway default = InlandNavigationExperiment::Truth::yes;
        in attribute otherUnderway :>> InlandNavigationExperiment::Assess::otherUnderway default = InlandNavigationExperiment::Truth::yes;
        in attribute portTurnProposed :>> InlandNavigationExperiment::Assess::portTurnProposed default = InlandNavigationExperiment::Truth::no;
        in attribute crossAheadProposed :>> InlandNavigationExperiment::Assess::crossAheadProposed default = InlandNavigationExperiment::Truth::no;
        in attribute circumstancesAdmit :>> InlandNavigationExperiment::Assess::circumstancesAdmit default = InlandNavigationExperiment::Truth::yes;
        out attribute powerPair :>> InlandNavigationExperiment::Assess::powerPair;
        out attribute headOnPresumed :>> InlandNavigationExperiment::Assess::headOnPresumed;
        out attribute riverRole :>> InlandNavigationExperiment::Assess::riverRole;
        out attribute ownRule18GiveWay :>> InlandNavigationExperiment::Assess::ownRule18GiveWay;
        out attribute otherRule18GiveWay :>> InlandNavigationExperiment::Assess::otherRule18GiveWay;
        out attribute ordinaryRole :>> InlandNavigationExperiment::Assess::ordinaryRole;
        out attribute headOnStarboardRequired :>> InlandNavigationExperiment::Assess::headOnStarboardRequired;
        out attribute agreedStarboardPassage :>> InlandNavigationExperiment::Assess::agreedStarboardPassage;
        out attribute rule17PortTurnRestricted :>> InlandNavigationExperiment::Assess::rule17PortTurnRestricted;
        out attribute crossAheadRestricted :>> InlandNavigationExperiment::Assess::crossAheadRestricted;
        out attribute candidateDirectionSupported :>> InlandNavigationExperiment::Assess::candidateDirectionSupported;
        in attribute otherNavigatingChannel :>> InlandNavigationExperiment::Assess::otherNavigatingChannel default = InlandNavigationExperiment::Truth::no;
        in attribute starboardTurnProposed :>> InlandNavigationExperiment::Assess::starboardTurnProposed default = InlandNavigationExperiment::Truth::yes;
        out attribute observedChannelContext : InlandNavigationExperiment::Truth = channelContext {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedCrossingChannel : InlandNavigationExperiment::Truth = crossingChannel {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedInSight : InlandNavigationExperiment::Truth = inSight {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedOtherConfinedToChannel : InlandNavigationExperiment::Truth = otherConfinedToChannel {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedOtherNavigatingChannel : InlandNavigationExperiment::Truth = otherNavigatingChannel {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedOwnKind : InlandNavigationExperiment::VesselKind = ownKind {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedOwnLengthM : ScalarValues::Real = ownLengthM {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedPassageAgreement : InlandNavigationExperiment::PassageAgreement = passageAgreement {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedRestrictedVisibility : InlandNavigationExperiment::Truth = restrictedVisibility {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedRiskOfCollision : InlandNavigationExperiment::Truth = riskOfCollision {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def General specializes InlandExtended::General {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::General::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::General";
        in attribute factsKnown :>> InlandExtended::General::factsKnown default = true;
        in attribute inlandWaters :>> InlandExtended::General::inlandWaters default = true;
        in attribute jurisdictionReviewed :>> InlandExtended::General::jurisdictionReviewed default = true;
        in attribute localProvisionsSatisfied :>> InlandExtended::General::localProvisionsSatisfied default = true;
        in attribute visualLookout :>> InlandExtended::General::visualLookout default = true;
        in attribute hearingLookout :>> InlandExtended::General::hearingLookout default = true;
        in attribute appropriateMeansUsed :>> InlandExtended::General::appropriateMeansUsed default = true;
        in attribute radarOperational :>> InlandExtended::General::radarOperational default = false;
        in attribute radarLongRangeUsed :>> InlandExtended::General::radarLongRangeUsed default = false;
        in attribute radarPlottingUsed :>> InlandExtended::General::radarPlottingUsed default = false;
        in attribute visibilityReviewed :>> InlandExtended::General::visibilityReviewed default = true;
        in attribute trafficDensityReviewed :>> InlandExtended::General::trafficDensityReviewed default = true;
        in attribute maneuverabilityReviewed :>> InlandExtended::General::maneuverabilityReviewed default = true;
        in attribute backgroundLightsReviewed :>> InlandExtended::General::backgroundLightsReviewed default = true;
        in attribute weatherCurrentReviewed :>> InlandExtended::General::weatherCurrentReviewed default = true;
        in attribute draftDepthReviewed :>> InlandExtended::General::draftDepthReviewed default = true;
        in attribute radarLimitsReviewed :>> InlandExtended::General::radarLimitsReviewed default = false;
        in attribute positiveAction :>> InlandExtended::General::positiveAction default = true;
        in attribute earlyAction :>> InlandExtended::General::earlyAction default = true;
        in attribute substantialAction :>> InlandExtended::General::substantialAction default = true;
        in attribute noNewCloseQuarters :>> InlandExtended::General::noNewCloseQuarters default = true;
        in attribute safePassingDistance :>> InlandExtended::General::safePassingDistance default = true;
        in attribute effectivenessMonitored :>> InlandExtended::General::effectivenessMonitored default = true;
        in attribute finallyClear :>> InlandExtended::General::finallyClear default = false;
        in attribute speedReductionNecessary :>> InlandExtended::General::speedReductionNecessary default = false;
        in attribute speedReduced :>> InlandExtended::General::speedReduced default = false;
        in attribute immediateDanger :>> InlandExtended::General::immediateDanger default = false;
        in attribute departureNecessary :>> InlandExtended::General::departureNecessary default = false;
        in attribute departureLimitedToNecessity :>> InlandExtended::General::departureLimitedToNecessity default = false;
        in attribute specialCircumstancesReviewed :>> InlandExtended::General::specialCircumstancesReviewed default = false;
        in attribute riskAssessment :>> InlandExtended::General::riskAssessment default = InlandExtended::Truth::no;
        in attribute approaching :>> InlandExtended::General::approaching default = false;
        in attribute bearingSteady :>> InlandExtended::General::bearingSteady default = false;
        in attribute largeTowOrCloseRange :>> InlandExtended::General::largeTowOrCloseRange default = false;
        in attribute otherRiskEvidence :>> InlandExtended::General::otherRiskEvidence default = false;
        out attribute rule1Applicable :>> InlandExtended::General::rule1Applicable;
        out attribute rule2DepartureAssessmentSupported :>> InlandExtended::General::rule2DepartureAssessmentSupported;
        out attribute rule5Supported :>> InlandExtended::General::rule5Supported;
        out attribute rule6Supported :>> InlandExtended::General::rule6Supported;
        out attribute rule7RiskPresent :>> InlandExtended::General::rule7RiskPresent;
        out attribute rule7FurtherAppraisalRequired :>> InlandExtended::General::rule7FurtherAppraisalRequired;
        out attribute rule8MonitorRequired :>> InlandExtended::General::rule8MonitorRequired;
        out attribute rule8CandidateSupported :>> InlandExtended::General::rule8CandidateSupported;
        out attribute assessmentSupported :>> InlandExtended::General::assessmentSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::General::completeComplianceEstablished;
        out attribute observedRiskAssessment : InlandExtended::Truth = riskAssessment {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def ChannelsAndTSS specializes InlandExtended::ChannelsAndTSS {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::ChannelsAndTSS::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::ChannelsAndTSS";
        in attribute factsKnown :>> InlandExtended::ChannelsAndTSS::factsKnown default = true;
        in attribute channel :>> InlandExtended::ChannelsAndTSS::channel default = false;
        in attribute ownSailing :>> InlandExtended::ChannelsAndTSS::ownSailing default = true;
        in attribute ownFishing :>> InlandExtended::ChannelsAndTSS::ownFishing default = false;
        in attribute otherConfined :>> InlandExtended::ChannelsAndTSS::otherConfined default = false;
        in attribute otherNavigatingChannel :>> InlandExtended::ChannelsAndTSS::otherNavigatingChannel default = false;
        in attribute crossingChannel :>> InlandExtended::ChannelsAndTSS::crossingChannel default = false;
        in attribute crossingImpede :>> InlandExtended::ChannelsAndTSS::crossingImpede default = false;
        in attribute followingChannel :>> InlandExtended::ChannelsAndTSS::followingChannel default = false;
        in attribute safePracticableStarboardEdge :>> InlandExtended::ChannelsAndTSS::safePracticableStarboardEdge default = false;
        in attribute nearObscuredBend :>> InlandExtended::ChannelsAndTSS::nearObscuredBend default = false;
        in attribute caution :>> InlandExtended::ChannelsAndTSS::caution default = false;
        in attribute bendSignal :>> InlandExtended::ChannelsAndTSS::bendSignal default = false;
        in attribute anchors :>> InlandExtended::ChannelsAndTSS::anchors default = false;
        in attribute avoidAnchoringPracticable :>> InlandExtended::ChannelsAndTSS::avoidAnchoringPracticable default = false;
        in attribute tss :>> InlandExtended::ChannelsAndTSS::tss default = false;
        in attribute usesLane :>> InlandExtended::ChannelsAndTSS::usesLane default = false;
        in attribute followsFlow :>> InlandExtended::ChannelsAndTSS::followsFlow default = false;
        in attribute clearSeparation :>> InlandExtended::ChannelsAndTSS::clearSeparation default = false;
        in attribute joinsLeaves :>> InlandExtended::ChannelsAndTSS::joinsLeaves default = false;
        in attribute atTermination :>> InlandExtended::ChannelsAndTSS::atTermination default = false;
        in attribute smallJoinAngle :>> InlandExtended::ChannelsAndTSS::smallJoinAngle default = false;
        in attribute crossesLane :>> InlandExtended::ChannelsAndTSS::crossesLane default = false;
        in attribute crossingAvoidable :>> InlandExtended::ChannelsAndTSS::crossingAvoidable default = false;
        in attribute rightAngleHeading :>> InlandExtended::ChannelsAndTSS::rightAngleHeading default = false;
        in attribute usesInshore :>> InlandExtended::ChannelsAndTSS::usesInshore default = false;
        in attribute canUseLane :>> InlandExtended::ChannelsAndTSS::canUseLane default = false;
        in attribute destinationException :>> InlandExtended::ChannelsAndTSS::destinationException default = false;
        in attribute immediateDanger :>> InlandExtended::ChannelsAndTSS::immediateDanger default = false;
        in attribute entersSeparationZone :>> InlandExtended::ChannelsAndTSS::entersSeparationZone default = false;
        in attribute fishingInZone :>> InlandExtended::ChannelsAndTSS::fishingInZone default = false;
        in attribute necessaryMaintenanceExemption :>> InlandExtended::ChannelsAndTSS::necessaryMaintenanceExemption default = false;
        in attribute necessaryCableExemption :>> InlandExtended::ChannelsAndTSS::necessaryCableExemption default = false;
        in attribute nearTermination :>> InlandExtended::ChannelsAndTSS::nearTermination default = false;
        in attribute terminationCaution :>> InlandExtended::ChannelsAndTSS::terminationCaution default = false;
        in attribute wideAvoidanceMargin :>> InlandExtended::ChannelsAndTSS::wideAvoidanceMargin default = false;
        in attribute otherFollowingLane :>> InlandExtended::ChannelsAndTSS::otherFollowingLane default = false;
        in attribute otherPower :>> InlandExtended::ChannelsAndTSS::otherPower default = false;
        in attribute earlySeaRoom :>> InlandExtended::ChannelsAndTSS::earlySeaRoom default = false;
        in attribute providedNonImpediment :>> InlandExtended::ChannelsAndTSS::providedNonImpediment default = false;
        in attribute lengthM :>> InlandExtended::ChannelsAndTSS::lengthM default = 1.2;
        out attribute channelNonImpediment :>> InlandExtended::ChannelsAndTSS::channelNonImpediment;
        out attribute channelCrossingProhibited :>> InlandExtended::ChannelsAndTSS::channelCrossingProhibited;
        out attribute channelBendSignalRequired :>> InlandExtended::ChannelsAndTSS::channelBendSignalRequired;
        out attribute channelAvoidAnchor :>> InlandExtended::ChannelsAndTSS::channelAvoidAnchor;
        out attribute channelSupported :>> InlandExtended::ChannelsAndTSS::channelSupported;
        out attribute limitedTssExemption :>> InlandExtended::ChannelsAndTSS::limitedTssExemption;
        out attribute inshorePermitted :>> InlandExtended::ChannelsAndTSS::inshorePermitted;
        out attribute separationEntryPermitted :>> InlandExtended::ChannelsAndTSS::separationEntryPermitted;
        out attribute tssNonImpediment :>> InlandExtended::ChannelsAndTSS::tssNonImpediment;
        out attribute ordinaryTssGeometrySupported :>> InlandExtended::ChannelsAndTSS::ordinaryTssGeometrySupported;
        out attribute tssSupported :>> InlandExtended::ChannelsAndTSS::tssSupported;
        out attribute exemptionScopeReviewRequired :>> InlandExtended::ChannelsAndTSS::exemptionScopeReviewRequired;
        out attribute completeComplianceEstablished :>> InlandExtended::ChannelsAndTSS::completeComplianceEstablished;
        out attribute observedChannel : ScalarValues::Boolean = channel {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedCrossingChannel : ScalarValues::Boolean = crossingChannel {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedLengthM : ScalarValues::Real = lengthM {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedOtherConfined : ScalarValues::Boolean = otherConfined {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedOtherNavigatingChannel : ScalarValues::Boolean = otherNavigatingChannel {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def RestrictedVisibility specializes InlandExtended::RestrictedVisibility {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::RestrictedVisibility::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::RestrictedVisibility";
        in attribute factsKnown :>> InlandExtended::RestrictedVisibility::factsKnown default = true;
        in attribute inSight :>> InlandExtended::RestrictedVisibility::inSight default = false;
        in attribute inOrNearRestricted :>> InlandExtended::RestrictedVisibility::inOrNearRestricted default = true;
        in attribute radarOnly :>> InlandExtended::RestrictedVisibility::radarOnly default = false;
        in attribute forwardOfBeam :>> InlandExtended::RestrictedVisibility::forwardOfBeam default = false;
        in attribute abeamOrAbaft :>> InlandExtended::RestrictedVisibility::abeamOrAbaft default = false;
        in attribute ownOvertaking :>> InlandExtended::RestrictedVisibility::ownOvertaking default = false;
        in attribute portTurn :>> InlandExtended::RestrictedVisibility::portTurn default = false;
        in attribute towardTargetTurn :>> InlandExtended::RestrictedVisibility::towardTargetTurn default = false;
        in attribute courseAlteration :>> InlandExtended::RestrictedVisibility::courseAlteration default = false;
        in attribute closeQuarters :>> InlandExtended::RestrictedVisibility::closeQuarters default = false;
        in attribute fogSignalForward :>> InlandExtended::RestrictedVisibility::fogSignalForward default = false;
        in attribute cannotAvoidForwardClose :>> InlandExtended::RestrictedVisibility::cannotAvoidForwardClose default = false;
        in attribute minimumSteerageSpeed :>> InlandExtended::RestrictedVisibility::minimumSteerageSpeed default = false;
        in attribute allWayOffNecessary :>> InlandExtended::RestrictedVisibility::allWayOffNecessary default = false;
        in attribute allWayOff :>> InlandExtended::RestrictedVisibility::allWayOff default = false;
        in attribute extremeCaution :>> InlandExtended::RestrictedVisibility::extremeCaution default = false;
        in attribute enginePowered :>> InlandExtended::RestrictedVisibility::enginePowered default = false;
        in attribute enginesReady :>> InlandExtended::RestrictedVisibility::enginesReady default = false;
        in attribute earlyAvoidance :>> InlandExtended::RestrictedVisibility::earlyAvoidance default = true;
        in attribute safeSpeedAdapted :>> InlandExtended::RestrictedVisibility::safeSpeedAdapted default = true;
        in attribute risk :>> InlandExtended::RestrictedVisibility::risk default = InlandExtended::Truth::yes;
        out attribute applicable :>> InlandExtended::RestrictedVisibility::applicable;
        out attribute avoidanceRequired :>> InlandExtended::RestrictedVisibility::avoidanceRequired;
        out attribute avoidPortTurn :>> InlandExtended::RestrictedVisibility::avoidPortTurn;
        out attribute avoidTowardTarget :>> InlandExtended::RestrictedVisibility::avoidTowardTarget;
        out attribute minimumSpeedRequired :>> InlandExtended::RestrictedVisibility::minimumSpeedRequired;
        out attribute engineReadinessRequired :>> InlandExtended::RestrictedVisibility::engineReadinessRequired;
        out attribute candidateSupported :>> InlandExtended::RestrictedVisibility::candidateSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::RestrictedVisibility::completeComplianceEstablished;
        out attribute observedInOrNearRestricted : ScalarValues::Boolean = inOrNearRestricted {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedInSight : ScalarValues::Boolean = inSight {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedRisk : InlandExtended::Truth = risk {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def LightsAndShapes specializes InlandExtended::LightsAndShapes {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::LightsAndShapes::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::LightsAndShapes";
        in attribute factsKnown :>> InlandExtended::LightsAndShapes::factsKnown default = true;
        in attribute night :>> InlandExtended::LightsAndShapes::night default = false;
        in attribute restrictedVisibility :>> InlandExtended::LightsAndShapes::restrictedVisibility default = false;
        in attribute lightsCarried :>> InlandExtended::LightsAndShapes::lightsCarried default = false;
        in attribute lightsDeemedNecessary :>> InlandExtended::LightsAndShapes::lightsDeemedNecessary default = false;
        in attribute makingWay :>> InlandExtended::LightsAndShapes::makingWay default = false;
        in attribute underway :>> InlandExtended::LightsAndShapes::underway default = true;
        in attribute anchored :>> InlandExtended::LightsAndShapes::anchored default = false;
        in attribute aground :>> InlandExtended::LightsAndShapes::aground default = false;
        in attribute specialAnchorage :>> InlandExtended::LightsAndShapes::specialAnchorage default = false;
        in attribute awayFromNavigation :>> InlandExtended::LightsAndShapes::awayFromNavigation default = false;
        in attribute sailAlsoPowered :>> InlandExtended::LightsAndShapes::sailAlsoPowered default = false;
        in attribute normalSailLightsPracticable :>> InlandExtended::LightsAndShapes::normalSailLightsPracticable default = true;
        in attribute chooseSmallSailAlternative :>> InlandExtended::LightsAndShapes::chooseSmallSailAlternative default = false;
        in attribute chooseSmallPowerAlternative :>> InlandExtended::LightsAndShapes::chooseSmallPowerAlternative default = false;
        in attribute chooseSmallStatusExemption :>> InlandExtended::LightsAndShapes::chooseSmallStatusExemption default = false;
        in attribute compositeUnit :>> InlandExtended::LightsAndShapes::compositeUnit default = false;
        in attribute gearBeyond150m :>> InlandExtended::LightsAndShapes::gearBeyond150m default = false;
        in attribute divingSmallDisplay :>> InlandExtended::LightsAndShapes::divingSmallDisplay default = false;
        in attribute obstruction :>> InlandExtended::LightsAndShapes::obstruction default = false;
        in attribute gearRestrictedTowing :>> InlandExtended::LightsAndShapes::gearRestrictedTowing default = false;
        in attribute partiallySubmerged :>> InlandExtended::LightsAndShapes::partiallySubmerged default = false;
        in attribute towLightingImpracticable :>> InlandExtended::LightsAndShapes::towLightingImpracticable default = false;
        in attribute assistanceTow :>> InlandExtended::LightsAndShapes::assistanceTow default = false;
        in attribute airActivity :>> InlandExtended::LightsAndShapes::airActivity default = false;
        in attribute nonDisplacement :>> InlandExtended::LightsAndShapes::nonDisplacement default = false;
        in attribute mooredProjectsIntoChannel :>> InlandExtended::LightsAndShapes::mooredProjectsIntoChannel default = false;
        in attribute mooredWidthBelow80 :>> InlandExtended::LightsAndShapes::mooredWidthBelow80 default = false;
        in attribute groupMoreThanTwoWide :>> InlandExtended::LightsAndShapes::groupMoreThanTwoWide default = false;
        in attribute groupWidthOver25 :>> InlandExtended::LightsAndShapes::groupWidthOver25 default = false;
        in attribute mooredParallel :>> InlandExtended::LightsAndShapes::mooredParallel default = false;
        in attribute shelteredBargeExemption :>> InlandExtended::LightsAndShapes::shelteredBargeExemption default = false;
        in attribute geographicBargeExemption :>> InlandExtended::LightsAndShapes::geographicBargeExemption default = false;
        in attribute allRequiredDisplaysPresent :>> InlandExtended::LightsAndShapes::allRequiredDisplaysPresent default = true;
        in attribute annexInstallationAccepted :>> InlandExtended::LightsAndShapes::annexInstallationAccepted default = true;
        in attribute otherLightsNonConfusing :>> InlandExtended::LightsAndShapes::otherLightsNonConfusing default = true;
        in attribute mode :>> InlandExtended::LightsAndShapes::mode default = InlandExtended::Mode::sail;
        in attribute lengthM :>> InlandExtended::LightsAndShapes::lengthM default = 1.2;
        in attribute towLengthM :>> InlandExtended::LightsAndShapes::towLengthM default = 0;
        in attribute towBreadthM :>> InlandExtended::LightsAndShapes::towBreadthM default = 0;
        in attribute objectLengthM :>> InlandExtended::LightsAndShapes::objectLengthM default = 0;
        out attribute valid :>> InlandExtended::LightsAndShapes::valid;
        out attribute displayLights :>> InlandExtended::LightsAndShapes::displayLights;
        out attribute displayShapes :>> InlandExtended::LightsAndShapes::displayShapes;
        out attribute smallSailAlternative :>> InlandExtended::LightsAndShapes::smallSailAlternative;
        out attribute smallPowerAlternative :>> InlandExtended::LightsAndShapes::smallPowerAlternative;
        out attribute smallStatusExemption :>> InlandExtended::LightsAndShapes::smallStatusExemption;
        out attribute anchorExemption :>> InlandExtended::LightsAndShapes::anchorExemption;
        out attribute bargeLightsRequired :>> InlandExtended::LightsAndShapes::bargeLightsRequired;
        out attribute ordinaryUnderwayPattern :>> InlandExtended::LightsAndShapes::ordinaryUnderwayPattern;
        out attribute statusPattern :>> InlandExtended::LightsAndShapes::statusPattern;
        out attribute anchorPattern :>> InlandExtended::LightsAndShapes::anchorPattern;
        out attribute groundingExtraRequired :>> InlandExtended::LightsAndShapes::groundingExtraRequired;
        out attribute groundingExtraPattern :>> InlandExtended::LightsAndShapes::groundingExtraPattern;
        out attribute anchorDeckIlluminationRequired :>> InlandExtended::LightsAndShapes::anchorDeckIlluminationRequired;
        out attribute sailMotorConeRequired :>> InlandExtended::LightsAndShapes::sailMotorConeRequired;
        out attribute outlyingGearDisplayRequired :>> InlandExtended::LightsAndShapes::outlyingGearDisplayRequired;
        out attribute outlyingGearPattern :>> InlandExtended::LightsAndShapes::outlyingGearPattern;
        out attribute obstructionDisplayRequired :>> InlandExtended::LightsAndShapes::obstructionDisplayRequired;
        out attribute obstructionPattern :>> InlandExtended::LightsAndShapes::obstructionPattern;
        out attribute airSupplement :>> InlandExtended::LightsAndShapes::airSupplement;
        out attribute rule31ClosestPossibleRequired :>> InlandExtended::LightsAndShapes::rule31ClosestPossibleRequired;
        out attribute rule28Reserved :>> InlandExtended::LightsAndShapes::rule28Reserved;
        out attribute mastheadTowStackCount :>> InlandExtended::LightsAndShapes::mastheadTowStackCount;
        out attribute longTowDiamondRequired :>> InlandExtended::LightsAndShapes::longTowDiamondRequired;
        out attribute towPattern :>> InlandExtended::LightsAndShapes::towPattern;
        out attribute partialTowOutlineLightMinimum :>> InlandExtended::LightsAndShapes::partialTowOutlineLightMinimum;
        out attribute partialTowIntermediateLightsRequired :>> InlandExtended::LightsAndShapes::partialTowIntermediateLightsRequired;
        out attribute partialTowMaxLightSpacingM :>> InlandExtended::LightsAndShapes::partialTowMaxLightSpacingM;
        out attribute practicabilityAlternativeReviewRequired :>> InlandExtended::LightsAndShapes::practicabilityAlternativeReviewRequired;
        out attribute displayEvidenceSupported :>> InlandExtended::LightsAndShapes::displayEvidenceSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::LightsAndShapes::completeComplianceEstablished;
        out attribute restrictedTowRamDisplayRequired :>> InlandExtended::LightsAndShapes::restrictedTowRamDisplayRequired;
        out attribute restrictedTowRamPattern :>> InlandExtended::LightsAndShapes::restrictedTowRamPattern;
        out attribute observedLengthM : ScalarValues::Real = lengthM {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedMode : InlandExtended::Mode = mode {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedRestrictedVisibility : ScalarValues::Boolean = restrictedVisibility {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedSailAlsoPowered : ScalarValues::Boolean = sailAlsoPowered {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def Signals specializes InlandExtended::Signals {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::Signals::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::Signals";
        in attribute factsKnown :>> InlandExtended::Signals::factsKnown default = true;
        in attribute inSight :>> InlandExtended::Signals::inSight default = false;
        in attribute approaching :>> InlandExtended::Signals::approaching default = false;
        in attribute powerPair :>> InlandExtended::Signals::powerPair default = false;
        in attribute underway :>> InlandExtended::Signals::underway default = true;
        in attribute meetingCrossing :>> InlandExtended::Signals::meetingCrossing default = false;
        in attribute withinHalfMile :>> InlandExtended::Signals::withinHalfMile default = false;
        in attribute overtaking :>> InlandExtended::Signals::overtaking default = false;
        in attribute intendLeaveOnPort :>> InlandExtended::Signals::intendLeaveOnPort default = false;
        in attribute intendOvertakeStarboard :>> InlandExtended::Signals::intendOvertakeStarboard default = false;
        in attribute asternPropulsion :>> InlandExtended::Signals::asternPropulsion default = false;
        in attribute passingAgreementReached :>> InlandExtended::Signals::passingAgreementReached default = false;
        in attribute otherProposalHeard :>> InlandExtended::Signals::otherProposalHeard default = false;
        in attribute proposalAccepted :>> InlandExtended::Signals::proposalAccepted default = false;
        in attribute doubt :>> InlandExtended::Signals::doubt default = false;
        in attribute bendOrObstruction :>> InlandExtended::Signals::bendOrObstruction default = false;
        in attribute heardBendSignal :>> InlandExtended::Signals::heardBendSignal default = false;
        in attribute leavingBerth :>> InlandExtended::Signals::leavingBerth default = false;
        in attribute restrictedVisibility :>> InlandExtended::Signals::restrictedVisibility default = false;
        in attribute makingWay :>> InlandExtended::Signals::makingWay default = false;
        in attribute anchored :>> InlandExtended::Signals::anchored default = false;
        in attribute aground :>> InlandExtended::Signals::aground default = false;
        in attribute mannedLastTow :>> InlandExtended::Signals::mannedLastTow default = false;
        in attribute compositeUnit :>> InlandExtended::Signals::compositeUnit default = false;
        in attribute chooseSmallEfficientAlternative :>> InlandExtended::Signals::chooseSmallEfficientAlternative default = false;
        in attribute efficientSoundAvailable :>> InlandExtended::Signals::efficientSoundAvailable default = true;
        in attribute specialAnchorage :>> InlandExtended::Signals::specialAnchorage default = false;
        in attribute pilotDuty :>> InlandExtended::Signals::pilotDuty default = false;
        in attribute distress :>> InlandExtended::Signals::distress default = false;
        in attribute assistanceRequired :>> InlandExtended::Signals::assistanceRequired default = false;
        in attribute distressSignalChosen :>> InlandExtended::Signals::distressSignalChosen default = false;
        in attribute attentionNeeded :>> InlandExtended::Signals::attentionNeeded default = false;
        in attribute attentionSignalNonConfusing :>> InlandExtended::Signals::attentionSignalNonConfusing default = false;
        in attribute attentionDoesNotDazzle :>> InlandExtended::Signals::attentionDoesNotDazzle default = false;
        in attribute signalEquipmentAccepted :>> InlandExtended::Signals::signalEquipmentAccepted default = true;
        in attribute mode :>> InlandExtended::Signals::mode default = InlandExtended::Mode::sail;
        in attribute lengthM :>> InlandExtended::Signals::lengthM default = 1.2;
        in attribute elapsedFogSignalS :>> InlandExtended::Signals::elapsedFogSignalS default = 0;
        in attribute shortBlastS :>> InlandExtended::Signals::shortBlastS default = 1;
        in attribute shortToleranceS :>> InlandExtended::Signals::shortToleranceS default = 0.1;
        in attribute prolongedBlastS :>> InlandExtended::Signals::prolongedBlastS default = 4;
        out attribute whistleRequired :>> InlandExtended::Signals::whistleRequired;
        out attribute bellRequired :>> InlandExtended::Signals::bellRequired;
        out attribute gongRequired :>> InlandExtended::Signals::gongRequired;
        out attribute efficientSoundRequired :>> InlandExtended::Signals::efficientSoundRequired;
        out attribute blastDurationsSupported :>> InlandExtended::Signals::blastDurationsSupported;
        out attribute dangerSignalRequired :>> InlandExtended::Signals::dangerSignalRequired;
        out attribute dangerMinimumShortBlasts :>> InlandExtended::Signals::dangerMinimumShortBlasts;
        out attribute maneuverSignalRequired :>> InlandExtended::Signals::maneuverSignalRequired;
        out attribute maneuverShortBlasts :>> InlandExtended::Signals::maneuverShortBlasts;
        out attribute answerSameSignalRequired :>> InlandExtended::Signals::answerSameSignalRequired;
        out attribute precautionUntilAgreementRequired :>> InlandExtended::Signals::precautionUntilAgreementRequired;
        out attribute prolongedBendSignalRequired :>> InlandExtended::Signals::prolongedBendSignalRequired;
        out attribute prolongedDepartureSignalRequired :>> InlandExtended::Signals::prolongedDepartureSignalRequired;
        out attribute smallFogAlternative :>> InlandExtended::Signals::smallFogAlternative;
        out attribute fogAnchorExemption :>> InlandExtended::Signals::fogAnchorExemption;
        out attribute fogPattern :>> InlandExtended::Signals::fogPattern;
        out attribute fogSignalIntervalMaxS :>> InlandExtended::Signals::fogSignalIntervalMaxS;
        out attribute fogSignalDue :>> InlandExtended::Signals::fogSignalDue;
        out attribute pilotIdentityOptionalBlasts :>> InlandExtended::Signals::pilotIdentityOptionalBlasts;
        out attribute distressSignalRequired :>> InlandExtended::Signals::distressSignalRequired;
        out attribute distressSignalMisuse :>> InlandExtended::Signals::distressSignalMisuse;
        out attribute attentionSignalPermitted :>> InlandExtended::Signals::attentionSignalPermitted;
        out attribute candidateSupported :>> InlandExtended::Signals::candidateSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::Signals::completeComplianceEstablished;
        out attribute legallyRam :>> InlandExtended::Signals::legallyRam;
        out attribute observedInSight : ScalarValues::Boolean = inSight {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedLengthM : ScalarValues::Real = lengthM {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedMode : InlandExtended::Mode = mode {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedPassingAgreementReached : ScalarValues::Boolean = passingAgreementReached {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
        out attribute observedRestrictedVisibility : ScalarValues::Boolean = restrictedVisibility {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def LightFixture specializes InlandExtended::LightFixture {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::LightFixture::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::LightFixture";
        in attribute kind :>> InlandExtended::LightFixture::kind default = InlandExtended::LightKind::masthead;
        in attribute lengthM :>> InlandExtended::LightFixture::lengthM default = 1.2;
        in attribute nominalArcDeg :>> InlandExtended::LightFixture::nominalArcDeg default = 225;
        in attribute measuredRangeNm :>> InlandExtended::LightFixture::measuredRangeNm default = 2;
        in attribute minimumMeasuredIntensityCd :>> InlandExtended::LightFixture::minimumMeasuredIntensityCd default = 5;
        in attribute colorX :>> InlandExtended::LightFixture::colorX default = 0.4;
        in attribute colorY :>> InlandExtended::LightFixture::colorY default = 0.4;
        in attribute flashesPerMinute :>> InlandExtended::LightFixture::flashesPerMinute default = 0;
        in attribute factsKnown :>> InlandExtended::LightFixture::factsKnown default = true;
        in attribute submergedTow :>> InlandExtended::LightFixture::submergedTow default = false;
        in attribute unmannedBarge :>> InlandExtended::LightFixture::unmannedBarge default = false;
        in attribute sailingUnderway :>> InlandExtended::LightFixture::sailingUnderway default = false;
        in attribute horizontalSectorEvidenceAccepted :>> InlandExtended::LightFixture::horizontalSectorEvidenceAccepted default = true;
        in attribute verticalSectorEvidenceAccepted :>> InlandExtended::LightFixture::verticalSectorEvidenceAccepted default = true;
        in attribute installationPositionEvidenceAccepted :>> InlandExtended::LightFixture::installationPositionEvidenceAccepted default = true;
        in attribute screensEvidenceAccepted :>> InlandExtended::LightFixture::screensEvidenceAccepted default = true;
        out attribute requiredRangeNm :>> InlandExtended::LightFixture::requiredRangeNm;
        out attribute requiredArcMinDeg :>> InlandExtended::LightFixture::requiredArcMinDeg;
        out attribute requiredArcMaxDeg :>> InlandExtended::LightFixture::requiredArcMaxDeg;
        out attribute requiredColor :>> InlandExtended::LightFixture::requiredColor;
        out attribute minimumIntensityCd :>> InlandExtended::LightFixture::minimumIntensityCd;
        out attribute requiredVerticalOuterDeg :>> InlandExtended::LightFixture::requiredVerticalOuterDeg;
        out attribute requiredOuterIntensityFraction :>> InlandExtended::LightFixture::requiredOuterIntensityFraction;
        out attribute flashSupported :>> InlandExtended::LightFixture::flashSupported;
        out attribute whiteChromaticity :>> InlandExtended::LightFixture::whiteChromaticity;
        out attribute greenChromaticity :>> InlandExtended::LightFixture::greenChromaticity;
        out attribute redChromaticity :>> InlandExtended::LightFixture::redChromaticity;
        out attribute yellowChromaticity :>> InlandExtended::LightFixture::yellowChromaticity;
        out attribute chromaticitySupported :>> InlandExtended::LightFixture::chromaticitySupported;
        out attribute fixtureSupported :>> InlandExtended::LightFixture::fixtureSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::LightFixture::completeComplianceEstablished;
        in attribute chromaticityEvidenceAccepted :>> InlandExtended::LightFixture::chromaticityEvidenceAccepted default = true;
        out attribute observedLengthM : ScalarValues::Real = lengthM {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def Installation specializes InlandExtended::Installation {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::Installation::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::Installation";
        in attribute lengthM :>> InlandExtended::Installation::lengthM default = 1.2;
        in attribute breadthM :>> InlandExtended::Installation::breadthM default = 0.42;
        in attribute mastheadHeightM :>> InlandExtended::Installation::mastheadHeightM default = 1;
        in attribute mastheadAboveSidelightsM :>> InlandExtended::Installation::mastheadAboveSidelightsM default = 1;
        in attribute aftAboveForwardM :>> InlandExtended::Installation::aftAboveForwardM default = 2;
        in attribute verticalStackSpacingM :>> InlandExtended::Installation::verticalStackSpacingM default = 1;
        in attribute lowestStackHeightM :>> InlandExtended::Installation::lowestStackHeightM default = 2;
        in attribute shapeDiameterM :>> InlandExtended::Installation::shapeDiameterM default = 0.6;
        in attribute shapeHeightM :>> InlandExtended::Installation::shapeHeightM default = 0.6;
        in attribute shapeSpacingM :>> InlandExtended::Installation::shapeSpacingM default = 1.5;
        in attribute forwardSectorCutoffDeg :>> InlandExtended::Installation::forwardSectorCutoffDeg default = 2;
        in attribute aftSectorCutoffDeg :>> InlandExtended::Installation::aftSectorCutoffDeg default = 5;
        in attribute allRoundObscuredDeg :>> InlandExtended::Installation::allRoundObscuredDeg default = 0;
        in attribute factsKnown :>> InlandExtended::Installation::factsKnown default = true;
        in attribute powered :>> InlandExtended::Installation::powered default = false;
        in attribute hasTwoMastheads :>> InlandExtended::Installation::hasTwoMastheads default = false;
        in attribute hasVerticalStack :>> InlandExtended::Installation::hasVerticalStack default = false;
        in attribute towingStack :>> InlandExtended::Installation::towingStack default = false;
        in attribute threeLightsEquallySpaced :>> InlandExtended::Installation::threeLightsEquallySpaced default = true;
        in attribute smallShapeReductionAccepted :>> InlandExtended::Installation::smallShapeReductionAccepted default = false;
        in attribute shapeBlack :>> InlandExtended::Installation::shapeBlack default = true;
        in attribute coneOrDiamond :>> InlandExtended::Installation::coneOrDiamond default = false;
        in attribute anchorLight :>> InlandExtended::Installation::anchorLight default = false;
        in attribute highSpeedAlternativeClaimed :>> InlandExtended::Installation::highSpeedAlternativeClaimed default = false;
        in attribute highSpeedAlternativeEvidenceAccepted :>> InlandExtended::Installation::highSpeedAlternativeEvidenceAccepted default = false;
        in attribute horizontalPlacementAccepted :>> InlandExtended::Installation::horizontalPlacementAccepted default = true;
        in attribute trimVisibilityAccepted :>> InlandExtended::Installation::trimVisibilityAccepted default = true;
        out attribute mastheadMinimumHeightM :>> InlandExtended::Installation::mastheadMinimumHeightM;
        out attribute mastheadHeightSupported :>> InlandExtended::Installation::mastheadHeightSupported;
        out attribute sidelightSeparationSupported :>> InlandExtended::Installation::sidelightSeparationSupported;
        out attribute stackSupported :>> InlandExtended::Installation::stackSupported;
        out attribute shapeSupported :>> InlandExtended::Installation::shapeSupported;
        out attribute sectorCutoffSupported :>> InlandExtended::Installation::sectorCutoffSupported;
        out attribute installationSupported :>> InlandExtended::Installation::installationSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::Installation::completeComplianceEstablished;
        out attribute observedLengthM : ScalarValues::Real = lengthM {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def SoundAppliance specializes InlandExtended::SoundAppliance {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::SoundAppliance::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::SoundAppliance";
        in attribute lengthM :>> InlandExtended::SoundAppliance::lengthM default = 1.2;
        in attribute fundamentalHz :>> InlandExtended::SoundAppliance::fundamentalHz default = 500;
        in attribute bandHz :>> InlandExtended::SoundAppliance::bandHz default = 500;
        in attribute measuredBandDb :>> InlandExtended::SoundAppliance::measuredBandDb default = 115;
        in attribute forward45Db :>> InlandExtended::SoundAppliance::forward45Db default = 111;
        in attribute otherDirectionsDb :>> InlandExtended::SoundAppliance::otherDirectionsDb default = 105;
        in attribute listeningPostDb :>> InlandExtended::SoundAppliance::listeningPostDb default = 100;
        in attribute bellDb :>> InlandExtended::SoundAppliance::bellDb default = 110;
        in attribute bellDiameterMm :>> InlandExtended::SoundAppliance::bellDiameterMm default = 300;
        in attribute strikerMassFraction :>> InlandExtended::SoundAppliance::strikerMassFraction default = 0.03;
        in attribute whistleSpacingM :>> InlandExtended::SoundAppliance::whistleSpacingM default = 0;
        in attribute minimumFrequencyDifferenceHz :>> InlandExtended::SoundAppliance::minimumFrequencyDifferenceHz default = 10;
        in attribute conformingWhistleFraction :>> InlandExtended::SoundAppliance::conformingWhistleFraction default = 1;
        in attribute factsKnown :>> InlandExtended::SoundAppliance::factsKnown default = true;
        in attribute directional :>> InlandExtended::SoundAppliance::directional default = false;
        in attribute forwardAligned :>> InlandExtended::SoundAppliance::forwardAligned default = true;
        in attribute positioningReviewed :>> InlandExtended::SoundAppliance::positioningReviewed default = true;
        in attribute combined :>> InlandExtended::SoundAppliance::combined default = false;
        in attribute twoWhistles :>> InlandExtended::SoundAppliance::twoWhistles default = false;
        in attribute higherFrequencyConforms :>> InlandExtended::SoundAppliance::higherFrequencyConforms default = false;
        in attribute simultaneous :>> InlandExtended::SoundAppliance::simultaneous default = false;
        in attribute manualBell :>> InlandExtended::SoundAppliance::manualBell default = true;
        in attribute corrosionResistant :>> InlandExtended::SoundAppliance::corrosionResistant default = true;
        in attribute clearTone :>> InlandExtended::SoundAppliance::clearTone default = true;
        in attribute bellFitted :>> InlandExtended::SoundAppliance::bellFitted default = false;
        in attribute gongFitted :>> InlandExtended::SoundAppliance::gongFitted default = false;
        in attribute gongDistinct :>> InlandExtended::SoundAppliance::gongDistinct default = false;
        out attribute minimumFundamentalHz :>> InlandExtended::SoundAppliance::minimumFundamentalHz;
        out attribute maximumFundamentalHz :>> InlandExtended::SoundAppliance::maximumFundamentalHz;
        out attribute minimumBandDb :>> InlandExtended::SoundAppliance::minimumBandDb;
        out attribute bandValid :>> InlandExtended::SoundAppliance::bandValid;
        out attribute combinedSupported :>> InlandExtended::SoundAppliance::combinedSupported;
        out attribute whistleSupported :>> InlandExtended::SoundAppliance::whistleSupported;
        out attribute bellSupported :>> InlandExtended::SoundAppliance::bellSupported;
        out attribute lowerExposurePreferred :>> InlandExtended::SoundAppliance::lowerExposurePreferred;
        out attribute equipmentSupported :>> InlandExtended::SoundAppliance::equipmentSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::SoundAppliance::completeComplianceEstablished;
        out attribute observedLengthM : ScalarValues::Real = lengthM {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def ExemptionsAndSpecialCases specializes InlandExtended::ExemptionsAndSpecialCases {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::ExemptionsAndSpecialCases::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::ExemptionsAndSpecialCases";
        in attribute factsKnown :>> InlandExtended::ExemptionsAndSpecialCases::factsKnown default = true;
        in attribute constructedBefore19801224 :>> InlandExtended::ExemptionsAndSpecialCases::constructedBefore19801224 default = false;
        in attribute legacyRulesSatisfied :>> InlandExtended::ExemptionsAndSpecialCases::legacyRulesSatisfied default = false;
        in attribute metricRepositionOnly :>> InlandExtended::ExemptionsAndSpecialCases::metricRepositionOnly default = false;
        in attribute certificateClaimed :>> InlandExtended::ExemptionsAndSpecialCases::certificateClaimed default = false;
        in attribute certificateIssued :>> InlandExtended::ExemptionsAndSpecialCases::certificateIssued default = false;
        in attribute certificateStillApplicable :>> InlandExtended::ExemptionsAndSpecialCases::certificateStillApplicable default = false;
        in attribute certificateOnboard :>> InlandExtended::ExemptionsAndSpecialCases::certificateOnboard default = false;
        in attribute lawEnforcement :>> InlandExtended::ExemptionsAndSpecialCases::lawEnforcement default = false;
        in attribute publicSafetyAuthorized :>> InlandExtended::ExemptionsAndSpecialCases::publicSafetyAuthorized default = false;
        in attribute blueLightChosen :>> InlandExtended::ExemptionsAndSpecialCases::blueLightChosen default = false;
        in attribute redYellowChosen :>> InlandExtended::ExemptionsAndSpecialCases::redYellowChosen default = false;
        in attribute supplementalNonInterfering :>> InlandExtended::ExemptionsAndSpecialCases::supplementalNonInterfering default = true;
        in attribute actualMechanicalRigidConnection :>> InlandExtended::ExemptionsAndSpecialCases::actualMechanicalRigidConnection default = false;
        in attribute movesAsOneVessel :>> InlandExtended::ExemptionsAndSpecialCases::movesAsOneVessel default = false;
        in attribute mooringBuoyFast :>> InlandExtended::ExemptionsAndSpecialCases::mooringBuoyFast default = false;
        in attribute specialRiverGeographyReviewed :>> InlandExtended::ExemptionsAndSpecialCases::specialRiverGeographyReviewed default = false;
        in attribute greatLakes :>> InlandExtended::ExemptionsAndSpecialCases::greatLakes default = false;
        in attribute westernRivers :>> InlandExtended::ExemptionsAndSpecialCases::westernRivers default = false;
        in attribute listed8925Water :>> InlandExtended::ExemptionsAndSpecialCases::listed8925Water default = false;
        in attribute seaplaneOnWater :>> InlandExtended::ExemptionsAndSpecialCases::seaplaneOnWater default = false;
        in attribute wigFlight :>> InlandExtended::ExemptionsAndSpecialCases::wigFlight default = false;
        in attribute wigOnWater :>> InlandExtended::ExemptionsAndSpecialCases::wigOnWater default = false;
        in attribute collisionRisk :>> InlandExtended::ExemptionsAndSpecialCases::collisionRisk default = false;
        in attribute distress :>> InlandExtended::ExemptionsAndSpecialCases::distress default = false;
        in attribute assistanceRequired :>> InlandExtended::ExemptionsAndSpecialCases::assistanceRequired default = false;
        in attribute authorizedAnnexIVSignal :>> InlandExtended::ExemptionsAndSpecialCases::authorizedAnnexIVSignal default = false;
        in attribute lengthM :>> InlandExtended::ExemptionsAndSpecialCases::lengthM default = 1.2;
        out attribute rule38Eligible :>> InlandExtended::ExemptionsAndSpecialCases::rule38Eligible;
        out attribute rule38RangeColorExemption :>> InlandExtended::ExemptionsAndSpecialCases::rule38RangeColorExemption;
        out attribute rule38MetricRepositionExemption :>> InlandExtended::ExemptionsAndSpecialCases::rule38MetricRepositionExemption;
        out attribute rule38HorizontalMastheadExemption :>> InlandExtended::ExemptionsAndSpecialCases::rule38HorizontalMastheadExemption;
        out attribute rule38PowerLightAlternative :>> InlandExtended::ExemptionsAndSpecialCases::rule38PowerLightAlternative;
        out attribute alternativeCertificateSupported :>> InlandExtended::ExemptionsAndSpecialCases::alternativeCertificateSupported;
        out attribute blueLightPermitted :>> InlandExtended::ExemptionsAndSpecialCases::blueLightPermitted;
        out attribute redYellowPermitted :>> InlandExtended::ExemptionsAndSpecialCases::redYellowPermitted;
        out attribute supplementalPriorityGranted :>> InlandExtended::ExemptionsAndSpecialCases::supplementalPriorityGranted;
        out attribute compositeUnit :>> InlandExtended::ExemptionsAndSpecialCases::compositeUnit;
        out attribute anchorRulesApplyToMooring :>> InlandExtended::ExemptionsAndSpecialCases::anchorRulesApplyToMooring;
        out attribute specialRiverRulesApply :>> InlandExtended::ExemptionsAndSpecialCases::specialRiverRulesApply;
        out attribute seaplaneGeneralKeepClear :>> InlandExtended::ExemptionsAndSpecialCases::seaplaneGeneralKeepClear;
        out attribute wigFlightKeepClear :>> InlandExtended::ExemptionsAndSpecialCases::wigFlightKeepClear;
        out attribute wigSurfacePowerRules :>> InlandExtended::ExemptionsAndSpecialCases::wigSurfacePowerRules;
        out attribute seaplaneEncounterRulesAlsoApply :>> InlandExtended::ExemptionsAndSpecialCases::seaplaneEncounterRulesAlsoApply;
        out attribute distressUseSupported :>> InlandExtended::ExemptionsAndSpecialCases::distressUseSupported;
        out attribute assessmentSupported :>> InlandExtended::ExemptionsAndSpecialCases::assessmentSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::ExemptionsAndSpecialCases::completeComplianceEstablished;
        out attribute observedLengthM : ScalarValues::Real = lengthM {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def CandidateAssessment specializes InlandExtended::CandidateAssessment {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::CandidateAssessment::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::CandidateAssessment";
        in attribute factsConsistent :>> InlandExtended::CandidateAssessment::factsConsistent default = true;
        in attribute inSight :>> InlandExtended::CandidateAssessment::inSight default = true;
        in attribute inOrNearRestricted :>> InlandExtended::CandidateAssessment::inOrNearRestricted default = false;
        in attribute generalSupported :>> InlandExtended::CandidateAssessment::generalSupported default = true;
        in attribute pairwiseSupported :>> InlandExtended::CandidateAssessment::pairwiseSupported default = true;
        in attribute restrictedVisibilitySupported :>> InlandExtended::CandidateAssessment::restrictedVisibilitySupported default = true;
        in attribute channelSupported :>> InlandExtended::CandidateAssessment::channelSupported default = true;
        in attribute tssSupported :>> InlandExtended::CandidateAssessment::tssSupported default = true;
        in attribute signalsSupported :>> InlandExtended::CandidateAssessment::signalsSupported default = true;
        in attribute displaySupported :>> InlandExtended::CandidateAssessment::displaySupported default = true;
        in attribute fixturesSupported :>> InlandExtended::CandidateAssessment::fixturesSupported default = true;
        in attribute installationSupported :>> InlandExtended::CandidateAssessment::installationSupported default = true;
        in attribute soundSupported :>> InlandExtended::CandidateAssessment::soundSupported default = true;
        in attribute specialCasesSupported :>> InlandExtended::CandidateAssessment::specialCasesSupported default = true;
        in attribute additionalApplicableClausesReviewed :>> InlandExtended::CandidateAssessment::additionalApplicableClausesReviewed default = true;
        out attribute candidateSupported :>> InlandExtended::CandidateAssessment::candidateSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::CandidateAssessment::completeComplianceEstablished;
        in attribute specialDisplaysSupported :>> InlandExtended::CandidateAssessment::specialDisplaysSupported default = true;
        in attribute passageProtocolSupported :>> InlandExtended::CandidateAssessment::passageProtocolSupported default = true;
        in attribute distressCatalogSupported :>> InlandExtended::CandidateAssessment::distressCatalogSupported default = true;
    }
    analysis def SpecialDisplays specializes InlandExtended::SpecialDisplays {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::SpecialDisplays::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::SpecialDisplays";
        in attribute factsKnown :>> InlandExtended::SpecialDisplays::factsKnown default = true;
        in attribute greatLakes :>> InlandExtended::SpecialDisplays::greatLakes default = false;
        in attribute useGreatLakesPowerAlternative :>> InlandExtended::SpecialDisplays::useGreatLakesPowerAlternative default = false;
        in attribute regionalPushAlternativeApplicable :>> InlandExtended::SpecialDisplays::regionalPushAlternativeApplicable default = false;
        in attribute chooseRegionalPushAlternative :>> InlandExtended::SpecialDisplays::chooseRegionalPushAlternative default = false;
        in attribute combinedSailingLantern :>> InlandExtended::SpecialDisplays::combinedSailingLantern default = false;
        in attribute optionalRedOverGreen :>> InlandExtended::SpecialDisplays::optionalRedOverGreen default = false;
        in attribute fishingCloseProximity :>> InlandExtended::SpecialDisplays::fishingCloseProximity default = false;
        in attribute shootingNets :>> InlandExtended::SpecialDisplays::shootingNets default = false;
        in attribute haulingNets :>> InlandExtended::SpecialDisplays::haulingNets default = false;
        in attribute netFast :>> InlandExtended::SpecialDisplays::netFast default = false;
        in attribute pairTrawling :>> InlandExtended::SpecialDisplays::pairTrawling default = false;
        in attribute purseSeine :>> InlandExtended::SpecialDisplays::purseSeine default = false;
        in attribute hamperedByGear :>> InlandExtended::SpecialDisplays::hamperedByGear default = false;
        in attribute pushedAhead :>> InlandExtended::SpecialDisplays::pushedAhead default = false;
        in attribute towedAlongside :>> InlandExtended::SpecialDisplays::towedAlongside default = false;
        in attribute alongsideBothSides :>> InlandExtended::SpecialDisplays::alongsideBothSides default = false;
        in attribute groupTow :>> InlandExtended::SpecialDisplays::groupTow default = false;
        in attribute towImpracticable :>> InlandExtended::SpecialDisplays::towImpracticable default = false;
        in attribute assistanceTow :>> InlandExtended::SpecialDisplays::assistanceTow default = false;
        in attribute unableToTowDisplay :>> InlandExtended::SpecialDisplays::unableToTowDisplay default = false;
        in attribute allPossibleTowIndication :>> InlandExtended::SpecialDisplays::allPossibleTowIndication default = false;
        in attribute bridgePassageLoweringNecessary :>> InlandExtended::SpecialDisplays::bridgePassageLoweringNecessary default = false;
        in attribute anchorCornerAlternative :>> InlandExtended::SpecialDisplays::anchorCornerAlternative default = false;
        in attribute mooredBothSides :>> InlandExtended::SpecialDisplays::mooredBothSides default = false;
        in attribute projectingBarge :>> InlandExtended::SpecialDisplays::projectingBarge default = false;
        in attribute specialBargeExemptionReviewed :>> InlandExtended::SpecialDisplays::specialBargeExemptionReviewed default = false;
        in attribute specialBargeExemption :>> InlandExtended::SpecialDisplays::specialBargeExemption default = false;
        in attribute seaplaneFullDisplayImpossible :>> InlandExtended::SpecialDisplays::seaplaneFullDisplayImpossible default = false;
        in attribute closestPossibleArrangementReviewed :>> InlandExtended::SpecialDisplays::closestPossibleArrangementReviewed default = false;
        in attribute optionalFishingSpacingAccepted :>> InlandExtended::SpecialDisplays::optionalFishingSpacingAccepted default = false;
        in attribute mode :>> InlandExtended::SpecialDisplays::mode default = InlandExtended::Mode::sail;
        in attribute lengthM :>> InlandExtended::SpecialDisplays::lengthM default = 1.2;
        out attribute greatLakesAlternativeAvailable :>> InlandExtended::SpecialDisplays::greatLakesAlternativeAvailable;
        out attribute greatLakesAlternativePattern :>> InlandExtended::SpecialDisplays::greatLakesAlternativePattern;
        out attribute regionalPushPattern :>> InlandExtended::SpecialDisplays::regionalPushPattern;
        out attribute sailingOptionalPatternPermitted :>> InlandExtended::SpecialDisplays::sailingOptionalPatternPermitted;
        out attribute fishingOptionalPattern :>> InlandExtended::SpecialDisplays::fishingOptionalPattern;
        out attribute pairTrawlSearchlightOptional :>> InlandExtended::SpecialDisplays::pairTrawlSearchlightOptional;
        out attribute optionalFishingRangeNm :>> InlandExtended::SpecialDisplays::optionalFishingRangeNm;
        out attribute optionalFishingMinSpacingM :>> InlandExtended::SpecialDisplays::optionalFishingMinSpacingM;
        out attribute groupTowPattern :>> InlandExtended::SpecialDisplays::groupTowPattern;
        out attribute bargeCornerPattern :>> InlandExtended::SpecialDisplays::bargeCornerPattern;
        out attribute bargeAlternativeRangeNm :>> InlandExtended::SpecialDisplays::bargeAlternativeRangeNm;
        out attribute bridgeLoweringPermitted :>> InlandExtended::SpecialDisplays::bridgeLoweringPermitted;
        out attribute displayAlternativeSupported :>> InlandExtended::SpecialDisplays::displayAlternativeSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::SpecialDisplays::completeComplianceEstablished;
    }
    analysis def PassageProtocol specializes InlandExtended::PassageProtocol {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::PassageProtocol::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::PassageProtocol";
        in attribute factsKnown :>> InlandExtended::PassageProtocol::factsKnown default = true;
        in attribute requiredExchange :>> InlandExtended::PassageProtocol::requiredExchange default = false;
        in attribute proposalSent :>> InlandExtended::PassageProtocol::proposalSent default = false;
        in attribute proposalReceived :>> InlandExtended::PassageProtocol::proposalReceived default = false;
        in attribute ownAgreement :>> InlandExtended::PassageProtocol::ownAgreement default = false;
        in attribute otherAgreement :>> InlandExtended::PassageProtocol::otherAgreement default = false;
        in attribute doubt :>> InlandExtended::PassageProtocol::doubt default = false;
        in attribute maneuverStarted :>> InlandExtended::PassageProtocol::maneuverStarted default = false;
        in attribute radioAgreement :>> InlandExtended::PassageProtocol::radioAgreement default = false;
        in attribute lawfulAlternative :>> InlandExtended::PassageProtocol::lawfulAlternative default = false;
        in attribute riskResolved :>> InlandExtended::PassageProtocol::riskResolved default = false;
        in attribute downboundWithCurrent :>> InlandExtended::PassageProtocol::downboundWithCurrent default = false;
        in attribute specialRiverPriority :>> InlandExtended::PassageProtocol::specialRiverPriority default = false;
        in attribute upboundOpposite :>> InlandExtended::PassageProtocol::upboundOpposite default = false;
        in attribute holdingForPassage :>> InlandExtended::PassageProtocol::holdingForPassage default = false;
        in attribute mannerAndPlaceProposed :>> InlandExtended::PassageProtocol::mannerAndPlaceProposed default = false;
        in attribute signalInitiated :>> InlandExtended::PassageProtocol::signalInitiated default = false;
        in attribute bridgePassageComplete :>> InlandExtended::PassageProtocol::bridgePassageComplete default = false;
        in attribute loweredLightsRestored :>> InlandExtended::PassageProtocol::loweredLightsRestored default = false;
        in attribute priorAgreement :>> InlandExtended::PassageProtocol::priorAgreement default = InlandExtended::Truth::no;
        out attribute currentAgreement :>> InlandExtended::PassageProtocol::currentAgreement;
        out attribute dangerSignalRequired :>> InlandExtended::PassageProtocol::dangerSignalRequired;
        out attribute precautionRequired :>> InlandExtended::PassageProtocol::precautionRequired;
        out attribute proposalRequired :>> InlandExtended::PassageProtocol::proposalRequired;
        out attribute holdRequired :>> InlandExtended::PassageProtocol::holdRequired;
        out attribute protocolSupported :>> InlandExtended::PassageProtocol::protocolSupported;
        out attribute agreementRetained :>> InlandExtended::PassageProtocol::agreementRetained;
        out attribute completeComplianceEstablished :>> InlandExtended::PassageProtocol::completeComplianceEstablished;
        out attribute observedRequiredExchange : ScalarValues::Boolean = requiredExchange {
            doc /* Supplied synthetic observation exposed for native cross-domain consistency checks.*/
        }
    }
    analysis def DistressCatalog specializes InlandExtended::DistressCatalog {
        doc /* Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.*/
        subject encounter :>> InlandExtended::DistressCatalog::encounter;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute productionAnalysis : ScalarValues::String = "InlandExtended::DistressCatalog";
        in attribute signalName :>> InlandExtended::DistressCatalog::signalName default = "SOS";
        in attribute factsKnown :>> InlandExtended::DistressCatalog::factsKnown default = true;
        in attribute distress :>> InlandExtended::DistressCatalog::distress default = false;
        in attribute assistanceRequired :>> InlandExtended::DistressCatalog::assistanceRequired default = false;
        in attribute chosen :>> InlandExtended::DistressCatalog::chosen default = false;
        in attribute authorizedRadioEquipment :>> InlandExtended::DistressCatalog::authorizedRadioEquipment default = false;
        in attribute supplementalOnly :>> InlandExtended::DistressCatalog::supplementalOnly default = false;
        in attribute whiteFlashesPerMinute :>> InlandExtended::DistressCatalog::whiteFlashesPerMinute default = 60;
        out attribute listedAnnexIVSignal :>> InlandExtended::DistressCatalog::listedAnnexIVSignal;
        out attribute radioSignal :>> InlandExtended::DistressCatalog::radioSignal;
        out attribute supplementalAid :>> InlandExtended::DistressCatalog::supplementalAid;
        out attribute useSupported :>> InlandExtended::DistressCatalog::useSupported;
        out attribute completeComplianceEstablished :>> InlandExtended::DistressCatalog::completeComplianceEstablished;
    }
}
