package BlueDogConfigurationSignalingReference {
    part lamp : MarineEquipment::Installation {
        attribute :>> identifier = "Hella NaviLED Trio reference, lamp and supplied cable only";
        attribute :>> source = "https://www.hellamarine.com/shop/navigation-lights/tri-colour/naviled-trio-tri-colour-navigation-lamp/";
        attribute :>> mode = "sailing, lamps continuously on";
        attribute :>> estimatedMassKg = 0.4;
        attribute :>> estimatedAverageBusW = 3.5;
        doc /* Supplier upper demand used conservatively for continuous sailing
         * lighting. No peak/inrush rating is inferred. Mount/support, sound,
         * other required displays and inverted visibility are unresolved.
         * This reference is NOT selected for IC-01 or NR-01. */
    }
    part lampAgainstSignalAllocation : MarineEquipment::Allocation {
        attribute :>> allocatedMassKg = BlueDogConfigurationEquipment::retained.signals.allocatedMassKg;
        attribute :>> averageBusLimitW = BlueDogConfigurationEquipment::retained.signals.averageBusLimitW;
        attribute :>> budgetMode = BlueDogConfigurationEquipment::retained.signals.budgetMode;
        ref part :>> selected = lamp;
    }
}
