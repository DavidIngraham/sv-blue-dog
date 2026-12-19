package BlueDogWingHealth {
    private import ScalarValues::*;
    doc /* Optional W105 drive-local indication for the second worm trial.
     * This is a virtual interface and a debugger-fed STM32 bench input.
     * No deployed transport or change to independent permission is implied. */
    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute version : Integer = 1;
        out attribute channel : Integer = 6;
        out attribute packetVersion : Integer = 2;
        out attribute periodMs : Integer = 100;
        out attribute delayMs : Integer = 50;
        out attribute maxAgeMs : Integer = 250;
        out attribute encoderBits : Integer = 14;
    }
    item def LocalReport {
        doc /* V2 packet in boot epoch, strictly increasing capture time and
         * sequence. Data carries version, reason (zero clear, one stalled,
         * two thermal), integrity word and five reserved zeroes. The local
         * latch reports detected faults. A seizure without motion demand
         * can remain latent. Neither command permission nor direct
         * knowledge of simulated load, seizure or position is conveyed. */
        attribute captureMs : Integer;
        attribute receivedMs : Integer;
        attribute epoch : Integer;
        attribute sequence : Integer;
        attribute reasonCode : Integer;
    }
    part trial {
        ref part installation = BlueDogWingFeedback::trial105;
        ref part controller : BlueDogFirmwareArchitecture::VesselControlRust;
        attribute selector : String = "worm.v2";
        attribute implementation : String = "projects/sailing/src/drive_health.rs";
        attribute interpretation : String = "projects/sailing/analysis/worm_physics.md";
        doc /* No arming before a valid report. After arming, stale or
         * missing evidence inhibits actuation and requests retrieval.
         * Reject malformed evidence and never clear a detected trip on
         * receipt of a subsequent healthy sample. Preserve independent
         * safety veto, existing encoder checks and first abort cause. */
    }
    verification def HealthTransport {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Inject delayed, missing, duplicated, expired and corrupt
         * messages. Check same-grant fault ordering and persistent inhibit,
         * including a late trip at completion. Separate actual jam onset,
         * detection, receipt and first request for team retrieval.
         * Compare both load signs and low grip during disabled holding.
         * Bound monitor energy and report latency independently. */
        objective acceptance {
            verify BlueDogSimulationRequirements::firmwareComparison;
            verify BlueDogSimulationRequirements::interfaceIsolation;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency settings from trial to Inputs;
    dependency packet from trial to LocalReport;
    dependency reference from trial to BlueDogWormDrive::experiment;
    dependency trialCheck from HealthTransport to trial;
}
