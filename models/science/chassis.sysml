package BlueDogChassis {
    private import ScalarValues::*;

    part def Backbone {
        doc /* C1 bonded PET-G structure inside the H1 glassed skin. Dimensions
         * in m in the hull frame. Positive x forward, y port and z up.
         * Blind heat-set inserts on reinforced locating pads for service
         * loads. Sleeves, captive plates and through-bolts internal to the
         * hull for loaded joints. No module fastener pierces the skin. */
        part portRail;
        part starboardRail;
        part transverseFrames;
        part aftBarrier;
        part rudderBarrier;
        part bowBarrier;
        part keelBox {
            part permanentCap;
            part seamBackers;
            part perimeterTabbing;
            doc /* Close the ballast and lower void together before installing
             * the independent lab trunk. Bond the three unpierced panels to
             * full-width underside straps. Fill joints and perimeter to the
             * structural shell, radius corners, continuously glass over the
             * top and turn up the walls. No sump, vent, fastener or sampling
             * path into this cell. Inspect and leak-test before covering. */
        }
        part batteryCradle;
        part mastTube;
        part stockTube;
        part serviceHatch;
        part sensorBay;
        part auxiliaryDriveMount;
        part sump;
        part pumpSpace {
            attribute fitted : Boolean = false;
            attribute dischargeOpen : Boolean = false;
            doc /* Clear equipment volume and withdrawal from above only.
             * No through-hull or live pump branch. Before fitting, check
             * pressure equalization, strainer service, backflow at heel and
             * inversion, PS1 isolation, current, duty and installed flow. */
        }
        attribute endX : Real = -0.575;
        attribute sternX : Real = -0.380;
        attribute bowX : Real = 0.275;
        attribute dryLabFloor : Real = -0.070;
        attribute capTop : Real = -0.171;
        doc /* Only the dry tray clears vertically. Below its floor the
         * inboard space is shared by the F1 receiver, wiring and lower
         * clearance. The ballast lid stays fixed even when the head moves. */
        attribute capGauge : Real = 0.003;
        attribute capLap : Real = 0.015;
        attribute jointGap : Real = 0.0006;
        attribute tabRise : Real = 0.025;
        attribute capFinish : Real = 0.001;
        doc /* Cap top is bare stock. Finish allowance includes seam glass.
         * Trial uniform glass return and 3 mm printed seam straps. Fit and
         * bonding to the as-built inside surface still require coupons. */
        attribute wingThicknessRatio : Real = 0.12;
        attribute retainedWingWaterKg : Real = 1.0;
        doc /* Inversion sensitivities only. Compare a freely vented rig with
         * an air-retaining elliptical section of equal area and aspect,
         * then retained water at the rig mass centre without air credit.
         * No assumed as-built seal, certified buoyancy or recovery credit. */
        attribute aftFrameX : Real = -0.155;
        attribute midFrameX : Real = 0.045;
        attribute foreFrameX : Real = 0.205;
        attribute web : Real = 0.0024;
        attribute railY : Real = 0.065;
        attribute railBase : Real = 0.005;
        attribute railHeight : Real = 0.024;
        attribute flangeWidth : Real = 0.016;
        attribute flangeGauge : Real = 0.005;
        attribute stemGauge : Real = 0.004;
        attribute padLength : Real = 0.020;
        attribute padDepth : Real = 0.012;
        attribute pilotDiameter : Real = 0.004;
        attribute pilotDepth : Real = 0.007;
        attribute panelInset : Real = 0.006;
        attribute frameHeight : Real = 0.022;
        attribute frameGauge : Real = 0.006;
        attribute tubeRadius : Real = 0.031;
        attribute tubeWall : Real = 0.003;
        attribute pumpX : Real = -0.255;
        attribute pumpY : Real = 0.105;
        attribute pumpLength : Real = 0.120;
        attribute pumpWidth : Real = 0.060;
        attribute pumpHeight : Real = 0.065;
        attribute stockRadius : Real = 0.014;
        attribute printLimit : Real = 0.250;
        attribute printDensity : Real = 1270;
        doc /* Trial stock and insert pilot dimensions pending coupon tests.
         * End, stern and bow are the after buoyancy, steering and forward
         * partitions. Keep the central sump separate from the ballast well,
         * the sampling path and the steering space. Air equalization and
         * electrical penetrations require independent immersion tests. */
    }

    part def DryPod {
        doc /* Individually sealed removable assembly. External mounting
         * flanges, sealed connectors and strain relief. Removing a pod
         * must not open adjacent boundaries. */
        part sealedCase;
        part mountingFeet;
        part connectorPanel;
    }

    part def Boundaries {
        part forepeak;
        part afterpeak;
        part steering;
        part mainBay;
        part labTrunk {
            doc /* F1 dry routing and service space behind an independently
             * sealed wet pocket. Do not open the lower keel to fit a lab. */
        }
        part ballastCell;
        doc /* Keep the peaks as separate passive buoyancy volumes. Isolate
         * steering, the central dry service space, lab and captive ballast.
         * The wet lab has a separate dry connector bay. A removable battery
         * requires its own retention, isolation and reviewed vent path. */
    }

    part serviceHull {
        doc /* SC-01 installed K1 structure. Keep C1 above as the dimension
         * reference and earlier rail comparison. Form the shell to a fitted
         * set of bonded half-bulkheads and use local transverse load frames,
         * with bonded glass plate webs at bearing height, floor knees at the
         * K1 cups, metal backing plates and serviceable, keyed drive drops.
         * No wet penetration by mounting screws. Retain each end cell,
         * steering, lab, keel and shoe independently of the main compartment.
         * The seal is a separate gasket compressed to a hard stop. The solar
         * carriers come off before the deck closure. No seal or buoyancy
         * credit from solar, loose equipment, the installed drives or pump.
         * SI units. Resistances are sizing assumptions pending coupons,
         * including laminate direction, wet ageing, print and adhesive data. */
        part shellFrames;
        part wingSeat;
        part helmSeat;
        part sealedLab;
        part passiveVolumes;
        part wiring;
        part pumpAccess;
        part solarClips;
        part compressionLands;
        part moduleReserves;
        attribute plateM : Real = 0.003;
        attribute bulkheadM : Real = 0.0024;
        attribute tabWidthM : Real = 0.012;
        attribute glassDensity : Real = 1850;
        attribute glassModulusPa : Real = 13000000000;
        attribute glassBendingPa : Real = 90000000;
        attribute glassShearPa : Real = 20000000;
        attribute glassBearingPa : Real = 45000000;
        attribute wetBondPa : Real = 2000000;
        attribute backingM : Real = 0.004;
        attribute plateClearanceM : Real = 0.00015;
        attribute deckSeatM : Real = 0.012;
        attribute gasketM : Real = 0.001;
        attribute sealFraction : Real = 0.25;
        attribute coverM : Real = 0.0025;
        attribute mountBoreM : Real = 0.0045;
        attribute toolM : Real = 0.010;
        attribute pumpFloorM : Real = 0.010;
        attribute wingMinX : Real = 0.060;
        attribute wingMaxX : Real = 0.191;
        attribute wingHalfY : Real = 0.045;
        attribute wingFootZ : Real = -0.048;
        attribute helmMinX : Real = -0.562;
        attribute helmMaxX : Real = -0.438;
        attribute helmHalfY : Real = 0.042;
        attribute helmFootZ : Real = -0.007;
        attribute dryHeadM : Real = 0.25;
        attribute invertedHeadM : Real = 0.66;
        attribute inspectionMultiplier : Real = 1.25;
        /* Mirror these inserts inside the main space. Wet fitting and
          * material qualification remain open. Cast US Composites FOAM-0204
          * off vessel, then gauge and weigh each moulding. 2 lb/ft3 is the
          * supplier free-rise nominal. The working mass allows 35 kg/m3.
          * The uptake fraction and thermal extremes are sensitivities, not
          * immersion ratings, operating limits or battery prescriptions. */
         attribute insertAftM : Real = -0.377;
         attribute insertToeForeM : Real = -0.192;
         attribute insertTowerForeM : Real = -0.325;
         attribute insertMainAftM : Real = -0.189;
         attribute insertMainForeM : Real = -0.047;
         attribute insertInnerM : Real = 0.076;
         attribute insertToeOuterM : Real = 0.110;
         attribute insertTowerOuterM : Real = 0.128;
         attribute insertMainOuterM : Real = 0.144;
         attribute insertToeBottomM : Real = -0.027;
         attribute insertToeTopM : Real = -0.007;
         attribute insertMainBottomM : Real = -0.020;
         attribute insertTopM : Real = 0.104;
         attribute insertDensity : Real = 35;
         attribute wetVolumeFraction : Real = 0.05;
         attribute sealPressurePa : Real = 101325;
         attribute sealReferenceK : Real = 293.15;
         attribute sealHotK : Real = 328.15;
         attribute sealColdK : Real = 273.15;
         attribute gasketForceMinPa : Real = 28000;
         attribute gasketForceMaxPa : Real = 106000;
         attribute screwMaxNm : Real = 0.11;
    }

    part allowance {
        doc /* C1 provisional kg allocations at the subsystem boundary.
         * Printed includes rails, partitions, floors, keel cap and straps, coamings, trunk and
         * cradle. Bonds exclude the outer laminate. Mounts include inserts,
         * retention, sleeves and backing. Seals include hatches and glands.
         * Drive kits include actuators, bearings, controls and housings.
         * Ancillaries cover signaling and leak detection. Control harness
         * and core case, battery support, fitted lab and wing are counted
         * elsewhere. No installed or measured mass claim. */
        attribute printedKg : Real = 1.10;
        attribute bondsKg : Real = 0.25;
        attribute mountsKg : Real = 0.22;
        attribute sealsKg : Real = 0.18;
        attribute mastDriveKg : Real = 0.46;
        attribute steeringKg : Real = 0.32;
        attribute ancillariesKg : Real = 0.10;
        attribute fixedKg : Real = printedKg + bondsKg + mountsKg + sealsKg + ancillariesKg;
        attribute installedKg : Real = fixedKg + mastDriveKg + steeringKg;
        attribute pumpGrowthKg : Real = 0.25;
        attribute fixedZ : Real = 0.020;
        attribute driveZ : Real = 0.045;
        doc /* Lump fixed items at midships and drives at their axes for
         * initial trim. Pump, hose, protection and fitting are a separate
         * future mass sensitivity. No pump capability or consumption in C1. */
    }
}
