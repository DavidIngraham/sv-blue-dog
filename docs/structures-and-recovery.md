# Manufacturing, structure and recovery

[Series guide](index.md) · Previous · [Sizing the hull and keel](sizing.md)

## How does a swept keel carry a laboratory?

![H1 profile, waterlines and lab section. A broad keel root houses the lab above the internal ballast.](figures/science-hull.png)

I want weed to slide down the forebody and off the bottom without catching on a bulb, cable or sensor. My [H1 candidate](../models/science/hull.sysml) blends the hull into a single swept keel. The leading edge moves aft by 262 mm over 360 mm of depth. The nearly vertical back edge leaves a long sole for internal ballast. The deck is flat for this first fit study.

The 1,320 × 380 mm envelope describes the finished surface after glassing. Thirteen horizontal sections define the [SolidCraft parent](../projects/hull/cad/H1/README.md). For a printed shell I would offset the substrate inward by the measured cured glass thickness, then add internal structure, split joints and service openings. I would keep joint steps, exposed fasteners and projecting sample fittings out of the weed path.

## What stays bonded?

I chose a glassed outer shell and a bonded PET-G chassis. The [C1 assembly](../projects/hull/cad/C1/README.md) uses three solid transverse partitions split on the centreline. A pair of longitudinal rails meets three transverse floor frames. Each rail breaks into four pieces at the frame stations. The printed parts fit the 250 mm build envelope individually. The native model includes the printed joints. The cured bonds and the wall thickness of the outer shell still need to be measured.

![C1 chassis showing bulkheads, transverse floors, rails, tube supports and reserved equipment volumes.](figures/c1-chassis.png)

Serviceable modules bolt to blind insert pads. A locating shoulder will take alignment loads. The mast, stock and ballast joints need internal metal sleeves and captive backing plates so tightening does not compress the plastic indefinitely. The first design places the bridges and pilot holes. The metal load paths and joints still need detailing.

I chose the **+275 mm forward bulkhead**, measured from mid-length towards the bow. Giving up 60 mm of equipment length gains 2.59 L of protected volume. The two ends and steering compartment together still displace only 17.74 L at full immersion. The loaded hull needs 19.99 L in fresh water.

![H1 flooded spaces, cap plan and cross section through a backed panel joint.](figures/c1-closure.png)

In the integral version, a permanent lid closes the entire lower keel at 171 mm below the construction datum. It protects 6.77 L including the ballast pocket. Three solid 3 mm panels meet on two backing strips. I would bond this assembly before closing the hull, fill the perimeter against the inside skin and glass continuously over the lid and 25 mm up the walls. The planned 1 mm finish leaves 5 mm to the lower limit of the reserved central space. The instrument itself is higher. The sump, sensor openings and all hardware stay above or outside this boundary.

A leak around the lab could flood the equipment bay. I want the ballast cell to stay dry even if I have to remove the instrument entirely. The [stability study](simulation-studies.md#will-it-come-back-upright) depends on that seal. Losing either the keel or steering compartment along with the main bay exhausts the displacement margin in the conservative model. I need to test the individual seals before the [flooding trial](validation-plan.md#what-happens-if-the-main-bay-floods).

The port rail carries a saddle for a 120 × 60 × 65 mm pump envelope. The fit study also reserves a vertical path to the deck. There is no pump or penetration. Before adding one I need a working strainer and pickup, pressure equalization, protection against siphoning during a roll, measured flow at installed lift and a protected electrical supply.

## Where does the science payload go?

I want to be able to change the part of the boat that touches the water. The [F1 fairing](../projects/hull/cad/F1/README.md) puts a removable 136 × 44 mm panel on the port side of the keel root. Its small window sits about 84 mm below the estimated upright waterline. The gold block reserves space for a sealed head. Both [commercial optical options](results.md#can-i-fit-the-bloom-sensors) exceed that space, and the [window starts to emerge](simulation-studies.md#will-the-optics-stay-underwater) as port rises. I would use a dummy head here for the first mechanical trial. In the workshop it pulls out sideways. A separate dry tray lifts out through the deck.

![F1 instrument head withdrawn to port, showing the curved gold face and permanent blue receiver.](figures/f1-open.png)

The blue receiver stays sealed with the panel removed. That’s what I need to prove first on the bench. The pocket may fill with water. A permanent wall and sealed cable connection must keep it out of the boat. There is just 3.25 mm between the trial header and the back of the head. I still need a workable electrical connection. The lower rim clears the glass around the keel lid by only 5 mm. A deeper probe needs an independent fairing outside the closed cell.

## What carries the keel loads?

The keel has to support the ballast with the instrument on the bench. I’d carry the glass around the opening into a fixed perimeter and tie that frame into the two floors either side. I’d keep the nose, opposite skin, lower closure and ballast supports continuous. The upright pieces below mark where the reinforcing glass needs to land. I haven’t sized the laminate or proved the joints.

![Upright ties from the fixed surround to two transverse floor frames with the ballast lid below.](figures/f1-support.png)

I would start with four recessed screws in blind inserts. The [attachment study](../projects/hull/cad/F1/README.md#attachment-comparison) compares a six-screw layout and a pair of screws with locating pins. The pins let the upper edge peel away under an outward pull. The extra screws lower the peak reaction in the simple model, but add two holes to cover and inspect. I’d try them if the face bows in the first fixture.

## Would I take the entire keel off?

**I want to be able to move one sealed ballast shoe between keels.** That would let me compare different blades without casting another 8 kg insert. I could also lift the hull, blade and shoe separately. Routine lab service should leave both structural joints locked.

![Exploded SolidCraft assembly showing the sealed hull, blue keel blade, orange ballast shoe and green lab.](figures/k1-apart.png)

The [K1 assembly](../projects/hull/cad/K1/README.md) closes the hull across the shoulder. Two keys extend down from the hull into closed sockets in the blade. Two more rise from the shoe. Each pair has transverse pins in sealed sleeves. Water can get into the sockets without gaining a path into the boat. I need to prove that on a fixture with the pins removed. The removable tail sits behind the blade, clear of the keys.

![Two floor ties and the blind sockets, transverse pins and dense insert with the outer envelopes hidden.](figures/k1-frame.png)

The upper sockets need to carry about 68 N·m in a trial sideways acceleration of three times gravity on the ballast alone. The lower pair carries about 14 N·m. I would carry bending through the bearing faces into the glass structure, then check how much the pins actually carry as the joints wear.

A second blade, K2, widens the middle sections while keeping the same shoe. Both assemblies clear in CAD. The [mass estimate](sizing.md#how-heavy-are-two-keel-joints) and [flooded comparison](simulation-studies.md#what-changes-with-a-separate-keel) make K1 worth a workshop trial. K0 keeps the integral keel and the same aft lab as a lighter comparison. The [transfer test](validation-plan.md#can-i-transfer-the-ballast) needs to include grit, repeated fitting and a missing lock.

The removable pack and instrument need independent access without disturbing the sealed core or bonded wing. I would start with a low pack position, a repeatable instrument datum and a removable ballast surrogate. Check cable strain, accessible service clearances, full and empty payload states, changing trim and the actual location of the water surface relative to the sensor.

Check steering at full travel and any propulsion opening with the [weed test](validation-plan.md#will-weed-slide-clear). Reweigh the complete assembly and test flotation, sealing, passive righting and retrieval with power removed. I need the actual weight and buoyancy of the glassed wing on the [loaded boat](results.md), including the wiring and radios high on the mast.

---

Continue with [Is a wing worth carrying?](sail-trade.md).
