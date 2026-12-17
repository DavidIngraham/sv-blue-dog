# Manufacturing, structure and recovery

[Science mission](index.md) · [Gorge archive](archive.md)

## How does a swept keel carry a laboratory?

![H1 profile, waterlines and lab section. A broad keel root houses the lab above the internal ballast.](figures/science-hull.png)

I want weed to slide down the forebody and off the bottom without catching on a bulb, cable or sensor. My [H1 candidate](../models/science/hull.sysml) blends the hull into a single swept keel. The leading edge moves aft by 262 mm over 360 mm of depth. The nearly vertical back edge leaves a long sole for internal ballast. The deck is flat for this first fit study.

The 1,320 × 380 mm envelope describes the finished surface after glassing. Thirteen horizontal sections define the [SolidCraft parent](../cad/hull/H1/README.md). For a printed shell I would offset the substrate inward by the measured cured glass thickness, then add internal structure, split joints and service openings. I would keep joint steps, exposed fasteners and projecting sample fittings out of the weed path.

## What stays bonded?

I chose a glassed outer shell and a bonded PET-G chassis. The [C1 assembly](../cad/hull/C1/README.md) uses three solid transverse partitions split on the centreline. A pair of longitudinal rails meets three transverse floor frames. Each rail breaks into four pieces at the frame stations. The printed parts fit the 250 mm build envelope individually. The native model includes the printed joints. The cured bonds and the wall thickness of the outer shell still need to be measured.

![C1 chassis showing bulkheads, transverse floors, rails, tube supports and reserved equipment volumes.](figures/c1-chassis.png)

Serviceable modules bolt to blind insert pads. A locating shoulder will take alignment loads. The mast, stock and ballast joints need internal metal sleeves and captive backing plates so tightening does not compress the plastic indefinitely. The first design places the bridges and pilot holes. The metal load paths and joints still need detailing.

I chose the **+275 mm forward bulkhead**, measured from mid-length towards the bow. Giving up 60 mm of equipment length gains 2.59 L of protected volume. The two ends and steering compartment together still displace only 17.74 L at full immersion. The loaded hull needs 19.99 L in fresh water.

![H1 flooded spaces, cap plan and cross section through a backed panel joint.](figures/c1-closure.png)

The permanent lid closes the entire lower keel at 171 mm below the construction datum. It protects 6.77 L including the ballast pocket. Three solid 3 mm panels meet on two backing strips. I would bond this assembly before closing the hull, fill the perimeter against the inside skin and glass continuously over the lid and 25 mm up the walls. The planned 1 mm finish leaves 5 mm below the lab. The sump, sensor openings and all hardware stay above or outside this boundary.

The [stability study](simulation-studies.md#will-it-come-back-upright) depends on that seal. Losing either the keel or steering compartment along with the main bay exhausts the displacement margin in the conservative model. I need to test the individual seals before the [flooding trial](validation-plan.md#what-happens-if-the-main-bay-floods).

The port rail carries a saddle for a 120 × 60 × 65 mm pump envelope. The fit study also reserves a vertical path to the deck. There is no pump or penetration. Before adding one I need a working strainer and pickup, pressure equalization, protection against siphoning during a roll, measured flow at installed lift and a protected electrical supply.

## Where does the science payload go?

H1 reserves a 155 × 64 mm box accessible from above. Its bottom is about 140 mm below the estimated waterline. The instrument needs a path from this box to a flush sampling face in the fixed keel fairing. The 6 mm allowance around the box is a fit check. It does not define the wall, gland or flange thickness. The optical path, sample flow, cable bends and withdrawal past the mast drive need checking against a real instrument.

The bottom 95 mm holds an estimated 8.55 kg of dense material after a simple inset. The proposed 8 kg takes most of that space. Measure a representative toe section with its glass, fasteners, adhesive and ballast before deciding how much sweep to keep.

The removable pack and instrument need independent access without disturbing the sealed core or bonded wing. I would start with a low pack position, a repeatable instrument datum and a removable ballast surrogate. Check cable strain, accessible service clearances, full and empty payload states, changing trim and the actual location of the water surface relative to the sensor.

Check steering at full travel and any propulsion opening with the [weed test](validation-plan.md#will-weed-slide-clear). Reweigh the complete assembly and test flotation, sealing, passive righting and retrieval with power removed. Retain the wing and rib studies as manufacturing evidence. Their mass distributions do not establish [SC-01](results.md) stability.
