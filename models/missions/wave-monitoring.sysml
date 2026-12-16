package BlueDogWaveMonitoringMission {
    requirement def RetainCoverageLimits {
        doc /* The wave-monitoring study shall exclude unsupported motion, wave dispersion, force balance and contact conditions from claimed observation coverage. */
    }
    requirement coverage : RetainCoverageLimits;
    dependency coverageNeed from coverage to BlueDogDockMission::coverage;
    action resolveRelativeFlow;
    action assessMotionAndObservation;
    allocate resolveRelativeFlow to BlueDogDockMission::system.vehicle.guidance;
    allocate assessMotionAndObservation to BlueDogDockMission::system.vehicle.payload;
    dependency propulsionNeed from resolveRelativeFlow to BlueDogPersistentMonitoring::traverseAndLoiter;
    dependency samplingNeed from assessMotionAndObservation to BlueDogMethaneScience::dissolvedMethane;
}
