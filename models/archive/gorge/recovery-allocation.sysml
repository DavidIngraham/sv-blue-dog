package BlueDogConfigurationRecovery {
    private import ScalarValues::*;
    part def Allocation {
        ref part vessel : MarineDesign::Design;
        ref part equipment : BlueDogConfigurationEquipment::EquipmentFit;
        attribute onboardAutonomous : Boolean;
        attribute teamKayak : Boolean;
        attribute protectedOnboardReserveWh : Real;
        attribute physicalEvidenceAccepted : Boolean = false;
        doc /* Requirement applicability and responsibility, not a waiver or a
         * compliance verdict. C-013/C-018/C-023 apply to every candidate.
         * R-005/R-001/R-002 and their propulsion-specific leaves apply only when
         * onboardAutonomous is selected. Primary safety, qualification, flotation,
         * retained records and recovery conspicuity remain applicable to both. */
    }
    part ic01 : Allocation {
        ref part :>> vessel = BlueDogConfigurationIC01::design;
        ref part :>> equipment = BlueDogConfigurationEquipment::fullFit;
        attribute :>> onboardAutonomous = true;
        attribute :>> teamKayak = false;
        attribute :>> protectedOnboardReserveWh = BlueDogConfigurationEnergyPolicy::currentMainReserveWh;
        doc /* Retain IC-01's voluntary independent onboard shore-recovery system
         * and separate backup bank. The main reserve does not replace R-002's
         * route assessment of that backup bank. Team retrieval at shore remains
         * necessary; onboard travel is not a claim of physical recovery evidence. */
    }
    part ic02 : Allocation {
        ref part :>> vessel = BlueDogConfigurationIC02::design;
        ref part :>> equipment = BlueDogConfigurationEquipment::fullFit;
        attribute :>> onboardAutonomous = ic01.onboardAutonomous;
        attribute :>> teamKayak = false;
        attribute :>> protectedOnboardReserveWh = ic01.protectedOnboardReserveWh;
        doc /* Same selected recovery responsibility as IC-01. IC-02 remains a
         * geometry-screen candidate with its own older battery; this allocation
         * does not transfer IC-01 energy or installation qualification. */
    }
    part ic03 : Allocation {
        ref part :>> vessel = BlueDogConfigurationIC03::design;
        ref part :>> equipment = BlueDogConfigurationEquipment::fullFit;
        attribute :>> onboardAutonomous = ic01.onboardAutonomous;
        attribute :>> teamKayak = false;
        attribute :>> protectedOnboardReserveWh = ic01.protectedOnboardReserveWh;
    }
    part nr01 : Allocation {
        ref part :>> vessel = BlueDogConfigurationNR01::design;
        ref part :>> equipment = BlueDogConfigurationEquipment::noRecoveryFit;
        ref part externalPlan = BlueDogTeamRecovery::plan;
        ref part recoveryTeam = BlueDogTeamRecovery::team;
        attribute :>> onboardAutonomous = false;
        attribute :>> teamKayak = true;
        attribute :>> protectedOnboardReserveWh = BlueDogConfigurationNR01::safetyHold.reserveWh;
        doc /* NR-01 allocates recovery to team members with a kayak. No recovery
         * propulsion, backup avionics or recovery bank is installed on the boat.
         * The existing two-hour safety hold is a sizing hypothesis pending team
         * response-time evidence, not an accepted kayak response commitment. */
    }
    dependency ic01Recovery from ic01 to BlueDogRequirements::autonomousShoreRecovery;
    dependency ic01Propulsion from ic01 to BlueDogRequirements::recoveryPropulsion;
    dependency ic01BackupEnergy from ic01 to BlueDogRequirements::recoveryEnergy;
    dependency ic02Recovery from ic02 to ic01;
    dependency ic03Recovery from ic03 to ic01;
    dependency nr01Recovery from nr01 to BlueDogTeamRecovery::retrieveVessel;
    dependency commonMeans from Allocation to GorgeChallenge::recoveryMeans;
    dependency commonReserve from Allocation to GorgeChallenge::courseRecoveryReserve;
    satisfy GorgeChallenge::recoveryMeans by ic01;
    satisfy GorgeChallenge::recoveryMeans by ic02;
    satisfy GorgeChallenge::recoveryMeans by ic03;
    satisfy GorgeChallenge::recoveryMeans by nr01;
    satisfy GorgeChallenge::capsizeRecovery by ic01;
    satisfy GorgeChallenge::capsizeRecovery by nr01;
    doc /* Satisfaction assertions name proposed responsible configurations;
     * verification remains inconclusive until accepted evidence is supplied. */
}
