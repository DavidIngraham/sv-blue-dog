package BlueDogGorgeIntegration {
    private import BlueDogConfigurationInstalledStorage::*;
    private import BlueDogPowerSupervisor::*;
    doc /* Archived configuration-specific mappings for reproduction only. */
    dependency challengeContribution from GorgeChallenge::transGorgeChallenge to BlueDogGoals::environmentalSampling;
    dependency exchangeObjective from ExchangePermitted to BlueDogRequirementsHandling::batteryServiceIsolation;
    dependency supplyObjective from SupplyQualified to BlueDogRequirementsOperation::brownoutRecovery;
    dependency readinessObjective from OperationPermitted to BlueDogRequirementsOperation::activationAuthority;
    dependency primarySupervision from BlueDogControlDeployment::nr01::controller to SupplyQualified;
    dependency independentSupervision from BlueDogArchitecturePhysical::ic01::recoveryController to SupplyQualified;
    dependency sailingSupervision from BlueDogArchitecturePhysical::ic01::primaryController to SupplyQualified;
    dependency driveTest from BlueDogVerificationRequirements::LowEnergyRecoveryVerification to DriveEligible;
    dependency bankTest from BlueDogVerificationRequirements::ServiceabilityVerification to BankSupervisor;
    dependency transferTest from BlueDogVerificationRequirements::LowEnergyRecoveryVerification to GrantSharedFeed;
    dependency updateTest from BlueDogVerificationRequirements::InstalledFirmwareVerification to BankSupervisor;
}
