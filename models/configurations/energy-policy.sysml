package BlueDogConfigurationEnergyPolicy {
    private import ScalarValues::*;
    private import SI::*;
    attribute currentMainReserveWh : Real = NumericalFunctions::max(mainContingency.reserveWh,
        BlueDogConfigurationNR01::safetyHold.reserveWh);
    doc /* Preserve the legacy contingency floor, but increase current main-bank
     * protection when the complete two-hour primary safety hold needs more.
     * Independent recovery energy is calculated from its own selected hardware. */
    part mainContingency {
        attribute identifier : String = "MAIN-LEGACY-CONTINGENCY";
        attribute motorW : Real = 50;
        attribute essentialW : Real = 8;
        attribute poweredSeconds : Real = 1800;
        attribute essentialSeconds : Real = 7200;
        attribute uncertainty : Real = 1.2;
        attribute reserveWh : Real = BlueDogRequirements::RecoveryReserveDemand(
            motorW*1 [W],essentialW*1 [W],poweredSeconds*1 [s],
            essentialSeconds*1 [s],uncertainty)/(3600 [J]);
        attribute independentBankTransferCredited : Boolean = false;
        attribute physicalRecoveryCredit : Boolean = false;
        doc /* Retained main-bank comparison floor, additional to the separate
         * recovery bank. It protects the legacy maneuver/essential-load contingency
         * in sizing, but is not proof of a second recovery path or energy available
         * after primary power loss. Do not subtract it from the independent bank or
         * add it as another battery's mass. Removal/reallocation needs a route and
         * casualty policy decision; merely installing a backup bank is insufficient. */
    }
    part def HarvestCondition {
        attribute identifier : String;
        attribute resourceFactor : Real;
        attribute evidenceAccepted : Boolean = false;
        attribute valid : Boolean = resourceFactor >= 0 and resourceFactor <= 1;
    }
    part noHarvest : HarvestCondition {
        attribute :>> identifier = "ZERO-HARVEST";
        attribute :>> resourceFactor = 0;
        doc /* Adverse environmental condition; does not remove installed hardware. */
    }
    part illustrativeSun : HarvestCondition {
        attribute :>> identifier = "ILLUSTRATIVE-SUN";
        attribute :>> resourceFactor = BlueDogConfigurations::assumptions.solarResourceFactor;
        doc /* Illustrative illuminated condition; actual chronology supplies dark,
         * cloud, mast/sail shadow and orientation factors. No route/season credit
         * is accepted and no battery reduction follows from this assumption. */
    }
    dependency reservePurpose from mainContingency to BlueDogRequirements::lowEnergyRecovery;
    dependency resourceEvidence from illustrativeSun to BlueDogRequirementsEnergy::energyEvidenceReadiness;
}
