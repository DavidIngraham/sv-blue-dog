package BlueDogKeels {
    private import ScalarValues::*;
    doc /* SC-01 workshop trade. K1 uses H1 lines. K0 is the integral C1
     * comparator with the same aft laboratory. F1 remains a separate fixture.
     * Design probes in m, kg and kg/m3, not qualified design loads. */

    part def LabTail {
        part independentHousing;
        part closedCableHeader;
        part removableBlank;
        part opticalProbe;
        doc /* Mount outside the load path. Withdraw aft with the boat supported
         * and isolated. Disconnect dry before withdrawal. Route up outside
         * the keel to an independently sealed hull feedthrough. A flooded
         * tail or missing connector shall not vent the hull, keel or shoe. */
    }
    part def Shoe {
        part closedSkin;
        part encapsulatedCore;
        part aftKey;
        part foreKey;
        attribute coreKg : Real = BlueDogScience::vessel.hull.ballastKg;
        doc /* One transferable assembly. Keep the same mating profile,
         * keys, mass, centre and identity across compatible keel bodies.
         * Do not open the enclosure to transfer the ballast. */
    }
    part def Body {
        part sealedBox;
        part upperSockets;
        part lowerSockets;
        part rootLocks;
        part shoeLocks;
        part aftSeat;
        doc /* Blind, floodable sockets with sealed transverse passages.
         * Opposing bearing faces transfer moment to permanent webs.
         * Independently lock each pin and restore a smooth cover. */
    }
    part def Modular {
        part closedHullFloor;
        part backedRootKeys;
        part keel : Body;
        part ballast : Shoe;
        part tail : LabTail;
        connect backedRootKeys to keel.upperSockets;
        connect ballast.aftKey to keel.lowerSockets;
        connect ballast.foreKey to keel.lowerSockets;
        connect tail.independentHousing to keel.aftSeat;
        doc /* K1. Neither sliding fit is a hull seal. Tie both root keys
         * to floors. Removal leaves three closed units. Support the hull,
         * isolated lab, keel and weighted shoe independently during service. */
    }
    part integral {
        part tail : LabTail;
        ref part frame = BlueDogScience::vessel.chassis;
        doc /* K0 retains the C1 lid and fixed internal ballast. */
    }
    part secondBlade : Body {
        doc /* K2 fit witness. Widen midspan only and retain the root and
         * shoe profiles, key engagement, bore positions and lab seat.
         * No second ballast assembly or second installation on the vessel. */
    }
    dependency transferableShoe from secondBlade::lowerSockets to BlueDogScience::options::modularKeel::ballast;
    part trial {
        attribute extraWidth : Real = 0.006;
        attribute coreChordRatio : Real = 0.86;
        attribute rootZ : Real = -BlueDogScience::vessel.hull.depth;
        attribute shoeZ : Real = -0.335;
        attribute rootAft : Real = BlueDogScience::vessel.chassis.aftFrameX;
        attribute rootFore : Real = BlueDogScience::vessel.chassis.midFrameX;
        attribute shoeAft : Real = -0.175;
        attribute shoeFore : Real = -0.080;
        attribute rootEngagement : Real = 0.064;
        attribute shoeEngagement : Real = 0.036;
        attribute keyLength : Real = 0.028;
        attribute keyWidth : Real = 0.030;
        attribute wall : Real = 0.002;
        attribute gap : Real = 0.0004;
        attribute pin : Real = 0.006;
        attribute bore : Real = 0.0064;
        attribute sleeve : Real = 0.010;
        attribute plug : Real = 0.005;
        attribute splitTravel : Real = 0.090;
        attribute capGauge : Real = 0.0015;
        attribute laminateDensity : Real = 1700;
        attribute hardwareDensity : Real = 7900;
        attribute fittingsKg : Real = 0.080;
        attribute replacedLidKg : Real = 0.1466;
        attribute netTargetKg : Real = 0.400;
        attribute probeX : Real = -0.285;
        attribute probeZ : Real = -0.270;
        attribute probeLength : Real = 0.140;
        attribute probeDiameter : Real = 0.0265;
        attribute tailTop : Real = -0.113;
        attribute tailEnd : Real = -0.340;
        attribute tailSeat : Real = -0.235;
        attribute tailWidth : Real = 0.044;
        attribute probeKg : Real = 0.190;
        attribute bondBand : Real = 0.010;
        doc /* Substitution against the H1 mass, same exterior and lab
         * allowance for both. Credit only C1 printed lid and straps as
         * removed, from the C1 CAD account. Count four new closure skins
         * gross. Fittings reserve covers local backing, locks, caps and
         * bonding. Compare actual residual mass against this allowance.
         * Probe envelope from the HAB-01A TriLux screen. */
    }
    action def Transfer {
        action isolateAndCradle;
        then action disconnectAndRemoveTail;
        then action supportAndUnlockShoe;
        then action lowerClosedShoe;
        then action removeKeelFromHull;
        then action gaugeAndLockReplacement;
        then action refitSameShoe;
        then action verifyDryBoundaries;
        then action restoreAndRecommission;
        doc /* Workshop only. Stop on loss of support, damaged bearing or
         * unmatched datum. Recheck locking, leakage and fitted wet load
         * after any interrupted work. Lab-only service leaves both joints locked. */
    }
    action exchange : Transfer;
    calc def ReadyAfterTransfer {
        in compatible : Boolean;
        in sameShoe : Boolean;
        in hullSealed : Boolean;
        in keelSealed : Boolean;
        in shoeSealed : Boolean;
        in rootPairLocked : Boolean;
        in toePairLocked : Boolean;
        in profileRestored : Boolean;
        in wetLoadChecked : Boolean;
        in recommissioned : Boolean;
        return ready : Boolean = compatible and sameShoe and hullSealed and keelSealed
            and shoeSealed and rootPairLocked and toePairLocked and profileRestored
            and wetLoadChecked and recommissioned;
        doc /* Necessary service evidence for this transfer. No permission
         * to launch. No continuity of commissioning through disconnect. */
    }
    dependency serviceCheck from exchange to ReadyAfterTransfer;
    dependency rootSupport from BlueDogScience::options::modularKeel::backedRootKeys to BlueDogScience::vessel::chassis::transverseFrames;
    dependency tailPower from BlueDogScience::options::modularKeel::tail::closedCableHeader to BlueDogScience::vessel::labCarrier::sealedFeedthrough;
    dependency commonLoad from trial to BlueDogScienceHull::study;
}
