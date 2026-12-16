package BlueDogAisVerification {
    private import BlueDogAisRequirements::*;
    verification primaryReceiver {
        subject installation = BlueDogConfigurationSharedInstallation::primary;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        ref part benchmark = BlueDogAisConfiguration::dualReceiver;
        doc /* Exercise installed N1 and vessel STM32. Compare dual Si4362 using
         * identical calibrated antenna input and workload. Measure J2 against
         * node target and budget separately from total chain allocation including
         * incremental host processing. Retain startup, mass and bus measurements.
         * Test sample gaps, shared gain overload, one lost channel, UART corruption,
         * time mapping uncertainty, node reset and queue loss under control deadlines. Confirm
         * that a stalled companion cannot block capture or imply visual coverage.
         * Compare time-tagged conducted bursts and independent encounter truth to
         * fusion output under full camera load. Sweep input level, unequal overlapping
         * bursts, interference and all required types on both channels. Check invalid
         * fields, frame and transport errors, duplicates, reversed order, minute
         * rollover and age just below, at and above the reviewed limit. Overflow
         * during disconnect, restart with queued data, restore health without data,
         * then inject fresh data. Include silent targets and independent optical
         * observations. Measure bus delta and startup peak. Link results to V-S-001
         * only within demonstrated installed conditions. */
        objective acceptance {
            verify reception;
            verify delivery;
            verify integrity;
            verify availability;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
}
