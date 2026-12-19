package BlueDogMemsNavigation {
    private import ScalarValues::*;
    private alias motion for BlueDogHeaveEstimation::Inputs;
    private alias vessel for BlueDogSailingLoop::Inputs;

    doc /* Primary navigation experiment for the NR-01 sailing loop. Reuses the
     * shared Rust application, IMU packet clock and heave output contract.
     * Processor deployments and safety and recovery policy are unchanged.
     * The hardware candidates identify ranges and resolution only. */

    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Job.sensor for navigation=mems. Delays, periods and injected
         * outage times in ms. Lever arm from CG in body forward-left-up metres.
         * Angles in radians. Acceleration in m/s². Field in microtesla in
         * east-north-up (ENU). Gyro rate in rad/s. Error values are residual
         * hypotheses after conditioning and decimation, not data sheet limits.
         * White errors and initial bias are triangular half widths. Random
         * walk increments scale with square root of elapsed seconds. Scenario
         * noise scales the errors. No installed calibration evidence. */
        out attribute imuPeriodMs : Integer = motion.capturePeriodMs;
        out attribute imuDelayMs : Integer = motion.deliveryDelayMs;
        out attribute gnssPeriodMs : Integer = 500;
        out attribute gnssDelayMs : Integer = 200;
        out attribute magPeriodMs : Integer = 200;
        out attribute magDelayMs : Integer = 100;
        out attribute leverM : Real [3] ordered nonunique = (0.08,0,0.04);
        out attribute gyroNoise : Real = 0.005;
        out attribute accelNoise : Real = 0.08;
        out attribute gyroBias : Real = 0.004;
        out attribute accelBias : Real = 0.04;
        out attribute gyroWalk : Real = 0.00015;
        out attribute accelWalk : Real = 0.002;
        out attribute gyroRange : Real = 2000*TrigFunctions::pi/180;
        out attribute accelRange : Real = 3*vessel.gravity;
        out attribute magFieldUT : Real [3] ordered nonunique = (5,18,-48);
        out attribute magNoise : Real = 0.6;
        out attribute magWalk : Real = 0.01;
        out attribute gnssNoiseM : Real [3] ordered nonunique = (0.6,0.6,1.2);
        out attribute gnssNoiseMps : Real [3] ordered nonunique = (0.08,0.08,0.16);
        out attribute imuGapStartMs : Integer = 0;
        out attribute imuGapDurationMs : Integer = 0;
    }

    analysis Filter {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Review values for compiled firmware. The simulation receives
         * only Inputs. The firmware has no access to the simulated errors.
         * These process and measurement standard deviations include assumed
         * discretization error. They need tuning against independent records.
         * GNSS standard deviations are grouped by ENU position then velocity.
         * Bias walk values are per square root second. */
        out attribute packetVersion : Integer = 2;
        out attribute historySamples : Integer = 8;
        out attribute gnssGate : Real = 22.46;
        out attribute magGate : Real = 16.27;
        out attribute magNormFraction : Real = 0.15;
        out attribute gnssSigma : Real [6] ordered nonunique = (0.25,0.25,0.5,0.05,0.05,0.1);
        out attribute magSigma : Real = 0.5;
        out attribute gyroSigma : Real = 0.01;
        out attribute accelSigma : Real = 0.35;
        out attribute gyroWalkSigma : Real = 0.00015;
        out attribute accelWalkSigma : Real = 0.002;
        out attribute leverM : Real [3] ordered nonunique = Inputs.leverM;
        out attribute gravity : Real = vessel.gravity;
        out attribute magFieldUT : Real [3] ordered nonunique = Inputs.magFieldUT;
    }

    item def BodyObservation :> BlueDogFirmwareArchitecture::PlatformObservation {
        attribute gyroRadPerS : Real [3] ordered nonunique;
        attribute specificForceMps2 : Real [3] ordered nonunique;
        doc /* V2 channel 1. Concatenate the two triples in this order in
         * Packet.data. Body forward-left-up differs from the simulator's
         * forward-right-down interface by reversing Y and Z. Specific force
         * includes gravity reaction and angular acceleration and centripetal
         * terms at the IMU. Packet version is common across the boot session.
         * Capture and delivery ms convert to ns with the same factor as V1. */
    }
    item def MagneticObservation :> BlueDogFirmwareArchitecture::PlatformObservation {
        attribute fieldUT : Real [3] ordered nonunique;
        doc /* V2 channel 5. Body forward-left-up field, 0.3 microtesla per
         * count. Check vector consistency before using it to aid attitude.
         * Local variation, iron distortion and motor interference need logs. */
    }
    item def PositionObservation :> BlueDogFirmwareArchitecture::PlatformObservation {
        attribute positionM : Real [3] ordered nonunique;
        attribute velocityMps : Real [3] ordered nonunique;
        doc /* V2 channel 0. Pack east, north, east rate, north rate, up,
         * up rate. Treat GNSS as referred to CG in the local ENU frame.
         * Antenna offsets, receiver filtering and multipath remain open. */
    }
    item def NavigationState {
        attribute valid : Boolean;
        attribute captureMs : Integer;
        attribute diagonalVariance : Real [15] ordered nonunique;
        item heave : BlueDogHeaveEstimation::MotionEstimate;
        doc /* At IMU capture. Covariance order is ENU position and velocity,
         * small body attitude error, gyro bias then acceleration bias. Units
         * are squares of metres, m/s, radians, rad/s and m/s² respectively.
         * The diagonal omits correlations. Heave retains separate acquisition
         * and timing. No transfer of buoyancy, wave phase or true pose. */
    }

    part primaryTrial {
        ref part loopTrial = BlueDogLoopVerification::experiment;
        attribute implementation : String = "projects/sailing/src";
        attribute procedure : String = "projects/sailing/analysis/mems_navigation.py";
        attribute assumptions : String = "projects/sailing/analysis/heave.md";
        doc /* Software trial. A right-multiplicative extended Kalman filter
         * propagates a quaternion, velocity, position and two bias vectors.
         * Matched aiding measurements correct the buffered capture and later
         * states are replayed. TRIAD uses inertial and magnetic vectors for
         * initial attitude. Check GNSS, field and IMU age independently.
         * Gates on normalized innovation squared and
         * field magnitude are provisional numerical choices. Check initial
         * alignment, loss and reacquisition independently of any mission
         * decision. A usable output is not a calibrated confidence bound.
         *
         * New voyages select mems. Explicit legacy or an older saved job
         * without a selection uses V1. Preserve the associated packet version
         * and software fingerprints when comparing recorded observations. */
    }
    verification def NavigationCheck {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Check gravity sign, axes, rotation, lever arm, saturation,
         * bias, magnetic rejection, ordering and delayed updates. Exercise
         * reset, gaps and old packet rejection. Compare software outputs in
         * native and browser jobs with identical profiles. Score valid states
         * at matched captures and report unavailable grants independently.
         * Pair complete closed loops across weather, waves, fault and traffic
         * cases on trial 105. Compare coverage, hazards, energy and recovery
         * through termination. See projects/sailing/tests/test_mems_navigation.py.
         * A hardware reference, magnetic survey, sensor calibration, timing,
         * parity and independent field data remain required for qualification. */
        objective acceptance {
            verify BlueDogSimulationRequirements::productionFirmware;
            verify BlueDogSimulationRequirements::sensorAndServiceModels;
            verify BlueDogSimulationRequirements::interfaceIsolation;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }

    dependency inertialBasis from Inputs to BlueDogConfigurationSharedInstallation::primary::harness;
    dependency positionBasis from Inputs to BlueDogConfigurationSharedInstallation::navigation::board;
    dependency firmwareProfile from primaryTrial to Filter;
    dependency parameters from primaryTrial to Inputs;
    dependency allocationBasis from primaryTrial to BlueDogArchitectureLogical::NavigationEstimation;
    dependency deployment from primaryTrial to BlueDogFirmwareArchitecture::VesselControlRust;
    dependency inertialUpdate from NavigationState to BodyObservation;
    dependency fieldAiding from NavigationState to MagneticObservation;
    dependency positionAiding from NavigationState to PositionObservation;
    dependency uncertainty from NavigationState to BlueDogPlanningArchitecture::UncertaintyDescription;
    dependency trialScope from NavigationCheck to primaryTrial;
    dependency stateUnderTest from NavigationCheck to NavigationState;
    dependency timeMatch from NavigationCheck to BlueDogSimulationInterfaces::WorldTruth;
    dependency heaveValidation from NavigationCheck to BlueDogHeaveEstimation::HeaveCheck;
    dependency pairedWing from NavigationCheck to BlueDogWingFeedback::trial105;
    dependency objectiveScope from NavigationCheck to BlueDogSimulationVerification::FirmwareInterfaceVerification;
}
