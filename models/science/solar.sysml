package BlueDogScienceSolar {
    private import ScalarValues::*;
    private import BlueDogScience::*;
    doc /* SC-01 H1 deck-only working design. Retain battery, deck,
     * wing and both as comparison cases on one protected sail schedule. No generation credit
     * for launch, propulsion, retrieval or an installed load. */
    part trial {
        ref part parent = vessel.hull;
        ref part budget = BlueDogScienceBudget::sail;
        ref part duty = BlueDogScienceBudget::inputs;
        attribute minimumDailyWh : Real = -budget.marginWh / duty.days;
        attribute assistMinimumDailyWh : Real = -BlueDogScienceBudget::hybrid.marginWh / duty.days;
        doc /* Two equal horizontal lanes in m. Split each length into
         * six equal modules with independent parallel leads.
         * One centered spanwise laminate per wing face clear of the pivot.
         * Blank intervals for seams and inactive cells enter via efficiency.
         * Tube envelope as conservative circular above-deck obstruction. */
        attribute deckLength : Real = 0.78;
        attribute deckWidth : Real = 0.086;
        attribute deckCenterX : Real = -0.12;
        attribute innerY : Real = 0.037;
        attribute shaftRadius : Real = vessel.chassis.tubeRadius;
        attribute thicknessRatio : Real = vessel.chassis.wingThicknessRatio;
        attribute faceSpan : Real = 1.0;
        attribute faceWidth : Real = 0.10;
        attribute axisGap : Real = 0.04;
        attribute pivot : Real = BlueDogScienceHull::steeringTrial.pivot;
        doc /* Assumed gross-area module efficiency, aggregate derating
         * for temperature, fouling and leads, conversion to stored Wh,
         * additional wing transfer, net charge limit in W and incremental
         * controller loads in W. No component or pack ratings implied. */
        attribute efficiency : Real = 0.20;
        attribute derating : Real = 0.85;
        attribute conversion : Real = 0.90;
        attribute rotary : Real = 0.95;
        attribute limitW : Real = 20;
        attribute awakeW : Real = 0.040;
        attribute channelW : Real = 0.020;
        attribute sleepW : Real = 0.005;
        attribute laminateKgM2 : Real = 2;
        attribute supportKg : Real = 0.20;
        attribute cells : Integer = 12;
        attribute bypassGroups : Integer = 3;
        attribute bypassCellLoss : Real = 0.6;
        doc /* Wind-relative heading and chord offsets in degrees.
         * Site proxy only. No course completion or heel distribution inferred.
         * Change resource, pointing and losses separately before downselection. */
        attribute headingDeg : Real = 60;
        attribute trimDeg : Real = 35;
        attribute lossFactor : Real = 0.75;
        attribute extraW : Real = 0.25;
    }
    dependency scope from trial to vessel::deckSolar;
    dependency reserve from trial to BlueDogScienceRequirements::protectedReturn;
    port def Lane {
        doc /* Six individually terminated sections per side. Keep the
         * two poles of each accessible for configuration and fault tests.
         * Isolate illuminated leads before pack service. */
    }
    part def DeckArray {
        port portLane : Lane;
        port starboardLane : Lane;
        attribute perSide : Integer = 6;
        attribute sectionLengthM : Real = trial.deckLength / perSide;
        attribute sectionWidthM : Real = trial.deckWidth;
        doc /* Two passive laminates. Section leads allow series links
         * on PD1 or independent parallel strings with a higher voltage cut.
         * No wing generation or rotary charging interface. */
        attribute arrayId : String = "PV2" {
            doc /* Primary SC-01 deck candidate. Removable port lane for service. Unquoted narrow cut, one PD1 tracker. No forward energy credit.*/
        }
        attribute cellsInSeries : Integer = cutStudy.narrowCount;
        attribute parallelStrings : Integer = 2 * perSide;
        attribute peakW : Real = parallelStrings * cellsInSeries * cutStudy.cellW * cutStudy.narrowWidthM / cutStudy.widthM {
            doc /* Bare cell area scaling before blocking, shade and conversion.*/
        }
        attribute thicknessM : Real = 0.002 {
            doc /* Assumed laminate envelope in metres above deck. Support allocation includes removable mounting and wiring.*/
        }
    }
    part def DeckCharger {
        port chargeF20 : Protected4S;
        port portInput : ~Lane;
        port starboardInput : ~Lane;
        part branchProtection {
            port leftLane : ~Lane;
            port rightLane : ~Lane;
            port combined;
            doc /* Twelve independent 12S paths. Require one branch fuse and reverse block per string. PD1 bench copper only supports eight paths. A revised combiner and current qualification are required.
             * Fused and reverse blocked before the J12 interruption. */
        }
        part tracker { port pvSum; port regulation; }
        part chargeStage { port controlled; port output4S : Protected4S; }
        connect portInput to branchProtection.leftLane;
        connect starboardInput to branchProtection.rightLane;
        connect branchProtection.combined to tracker.pvSum;
        connect tracker.regulation to chargeStage.controlled;
        connect chargeStage.output4S to chargeF20;
        ref part protectedPack = trialPack;
        attribute controller : String = "TI BQ25756ERRVR candidate";
        attribute minimumInputV : Real = 4.2;
        attribute maximumInputV : Real = 36;
        doc /* One PD1 converter. Keep reverse and bypass off. Hold charging
         * disabled through reset, stale or absent pack permission, submersion,
         * invalid temperature, isolation or protection fault. Require fresh
         * configuration and permission before restart. Separate pack and PV
         * disconnects. No PV backfeed to PS1 or load bus during exchange.
         * PS1 retains load authority. VC1 receives status only for planning.
         * Verify termination with concurrent loads and loss of either source. */
    }
    part cutStudy {
        doc /* LinkSolar 125 mm Ne3 sixths are nominal bare-cell catalogue
         * values. Narrow strips are an unquoted area scaling sensitivity.
         * All gap, bypass and voltage retention values are trial assumptions. */
        attribute lengthM : Real = 0.125;
        attribute widthM : Real = 0.0208;
        attribute count : Integer = 4;
        attribute narrowWidthM : Real = 0.00625;
        attribute narrowCount : Integer = 12;
        attribute cellV : Real = 0.625;
        attribute cellW : Real = 0.63;
        attribute cellG : Real = 1.1;
        attribute gapM : Real = 0.0005;
        attribute hotFraction : Real = 0.85;
        attribute bypassV : Real = 0.35;
        attribute blockingV : Real = 0.05;
    }
    dependency reporting from vessel::core::pd1::solarCharger to vessel::core::vc1;
    dependency service from vessel::core::pd1::solarCharger to BlueDogConfigurationInstalledStorage::ExchangePermitted;
}
