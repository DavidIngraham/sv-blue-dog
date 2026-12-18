package BlueDogAnalysisUltrasonicWindW1E {
    private import ScalarValues::*;
    private alias design for BlueDogConfigurationUltrasonicWindW1E::compact;
    private alias prior for BlueDogConfigurationUltrasonicWindW1C::candidate;
    analysis Screen {
        out attribute headDiameterM : Real = design.headDiameterM;
        out attribute pcbDiameterM : Real = design.pcbDiameterM;
        out attribute mountingCircleM : Real = design.mountingCircleM;
        out attribute gapM : Real = design.gapM;
        out attribute reflectorDiameterM : Real = design.reflectorDiameterM;
        out attribute tubeDiameterM : Real = design.tubeDiameterM;
        out attribute boreM : Real = design.boreM;
        out attribute canDiameterM : Real = design.canDiameterM;
        out attribute canHeightM : Real = design.canHeightM;
        out attribute seatRadialM : Real = design.seatRadialM;
        out attribute narrowFullWidthDeg : Real = design.narrowFullWidthDeg;
        out attribute nominalFullWidthDeg : Real = design.nominalFullWidthDeg;
        out attribute broadFullWidthDeg : Real = design.broadFullWidthDeg;
        out attribute capacitanceF : Real = design.capacitanceF;
        out attribute busResistorOhm : Real = design.busResistorOhm;
        out attribute postAllowanceM : Real = design.postAllowanceM;
        out attribute toleranceM : Real = design.toleranceM;
        out attribute listingUsd : Real = design.listingUsd;
        out attribute distributor20Usd : Real = design.distributor20Usd;
        out attribute distributor40Usd : Real = design.distributor40Usd;
        out attribute pcbImportFraction : Real = design.pcbImportFraction;
        out attribute elementImportScenario : Real = design.elementImportScenario;
        out attribute distributorImportScenario : Real = design.distributorImportScenario;
        out attribute freightScenarioUsd : Real = design.freightScenarioUsd;
        out attribute carrierHz : Real = prior.carrierHz;
        out attribute soundSpeedMps : Real = prior.soundSpeedMps;
        out attribute gapStepM : Real = prior.gapStepM;
        out attribute seriesResistancePerLeadOhm : Real = prior.seriesResistancePerLeadOhm;
        out attribute partsLimitUsd : Real = prior.partsLimitUsd;
        out attribute contingencyFraction : Real = prior.contingencyFraction;
        out attribute minimumBuy : Integer = design.minimumBuy;
        out attribute element : String = design.element;
        out attribute alternative : String = design.alternative;
        out attribute buffer : String = design.buffer;
        out attribute burstCycles : Integer = prior.burstCycles;
        out attribute separationM : Real = mountingCircleM / RealFunctions::sqrt(2.0);
        out attribute pathM : Real = RealFunctions::sqrt(separationM ** 2 + 4 * gapM ** 2);
        out attribute flightS : Real = pathM / soundSpeedMps;
        out attribute shiftS : Real = RealFunctions::sqrt(separationM ** 2 + 4 * (gapM + gapStepM) ** 2) / soundSpeedMps - flightS;
        out attribute sensitivitySPerMps : Real = 2 * separationM / soundSpeedMps ** 2;
        out attribute postMarginM : Real = separationM / 2 - tubeDiameterM / 2 - postAllowanceM - toleranceM;
        out attribute edgeMarginM : Real = reflectorDiameterM / 2 - separationM / 2 - postAllowanceM - toleranceM;
        out attribute rimM : Real = (headDiameterM - mountingCircleM - canDiameterM) / 2 - seatRadialM;
        objective nominalFit {
            require constraint corridor { postMarginM > 0 and edgeMarginM > 0 }
            require constraint housing { rimM > 0 and pcbDiameterM < headDiameterM and tubeDiameterM > boreM }
        }
    }
}
