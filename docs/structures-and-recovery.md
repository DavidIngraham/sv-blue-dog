# Manufacturing, structure and recovery

[Series guide](index.md) · Previous · [Sizing the hull and keel](sizing.md)

The H1 drawings below describe a 1.32 m reference. The [compact packaging study](../projects/vessel/assembly/candidates/compact/README.md) carries the load paths into the 1.20 m envelope. It still needs a new displacement, damage and access check.

## How does a swept keel carry a laboratory?

![H1 profile, waterlines and lab section. A broad keel root houses the lab above the internal ballast.](figures/science-hull.png)

I want weed to slide down the forebody and off the bottom without catching on a bulb, cable or sensor. My [H1 candidate](../models/science/hull.sysml) blends the hull into a single swept keel. The leading edge moves aft by 262 mm over 360 mm of depth. The nearly vertical back edge leaves a long sole for internal ballast. The deck is flat for this first fit study.

The 1,320 × 380 mm envelope describes the finished surface after glassing. Thirteen horizontal sections define the [SolidCraft parent](../projects/vessel/assembly/cad/H1/README.md). For a printed shell I would offset the substrate inward by the measured cured glass thickness, then add internal structure, split joints and service openings. I would keep joint steps, exposed fasteners and projecting sample fittings out of the weed path.

## How much margin does the assembly have?

I would build from the [960 mm drawing configuration](../projects/vessel/assembly/candidates/reference/cad/README.md). Its 1,033 modeled solids weigh an estimated 23.984 kg. After allowing for missing services and hardware the estimate is 25.592 kg. The 720 mm kit with shoulders has 1,043 solids, weighs 24.003 kg as drawn and reaches 25.618 kg with provisions. The [bill of materials](../projects/vessel/assembly/candidates/reference/cad/BOM.csv) and [drive list](../projects/vessel/actuation/servo/cad/BOM.csv) identify purchased parts and the fits still to prove. In particular, the mast feedthrough must carry the sensor and radio signals through every rotation. I need an assembled weight, a harness and fastener count and a wet leak test before a release.

With the 960 mm wing the estimated longitudinal centre moves from 49.8 to 80.4 mm aft of mid-length. The hull goes from 0.78° bow-down to 1.40° bow-up. The simulator's hull and reference appendages put the stern about 117 mm above the water, down from 157 mm. The [sealed K1 body by itself](../projects/vessel/assembly/candidates/reference/cad/Service-checks.json) gives 108 mm. I would use the lower estimate to plan a dry fit and verify draft on a test stand. At 30° heel the low aft panel edge has about 55 mm of clearance in still water. Level trim would require about 521 kg·mm of forward moment. I would weigh the aft frame and lab before changing pack location.

[SC-028](../models/science/requirements.sysml) is a provisional check against the weakest conditioned material and joint properties. It calls for resistance divided by demand of at least 1.5 for first yield, 2 for ductile rupture or buckling and 3 for brittle damage such as bond failure or bearing crush. I also need the assembly to work and stay sealed at service load. The initial fatigue screen limits cumulative damage to 0.25. These are design assumptions pending measurements.

The [finite element beam screen](../projects/vessel/assembly/candidates/reference/cad/rig.md) combines a broadside 12 m/s wind with one gravity of transverse acceleration. With the X frame and a range of stiffness assumptions, the 960 mm wing moves 42–74 mm at the tip, straddling the 48 mm service limit. The 720 mm wing moves 16–27 mm against 36 mm. At 20 m/s and three gravities the 960 mm upper bearing reaction reaches 1,506 N including the pinion load. The large calculated motion makes a small-deflection model unreliable there. Neither kit has a demonstrated structural margin.

## Can the rudder shed a strand?

The [R1 steering study](../projects/vessel/assembly/candidates/reference/cad/Rudder/README.md) compares a square blade, a swept blade and the swept blade with a fixed guide and overlapping discs around the stock. I chose the covered version for a tow fixture. Sweep alone leaves 64 mm of shaft exposed. Covering a vertical blade alone leaves no downward slope to guide a sliding stem. Fine line can still enter either 1.5 mm gap. A steep upward flow can hold debris against the upper edge even with sweep.

At 1.5 m/s and 12° helm, the assumed quarter-chord pressure point moves across the pivot. The estimated hinge moment reverses sense and its magnitude drops from 0.554 to 0.414 Nm. At 35% chord it changes from 0.333 to 0.636 Nm instead. Adding a 0.05 Nm seal allowance exceeds the reduced drive estimate. The [two-grid section comparison](../projects/vessel/assembly/candidates/reference/cad/Rudder/README.md#drag-and-steering-sensitivity) also suggests less steering lift and greater drag around the shaft. I would remove any compensation based on the old load direction, preserve measured position feedback and the independent trip, and test smaller helm demands only where the boat can still turn safely. A jam requires recovery. The geometry earns no weed-release credit.

## How stiff must the supports be?

The geared mast sends an estimated 532 N into the upper support at service load. Two box sections of glass laminate carry that load into fitted rings. At the larger 1,506 N exposure, the calculated resistance to shear is just 2.12 times demand. Four continuous glass-epoxy facings raise it to 3.54. Their joints need particular care. The [wet bond estimate](../projects/vessel/assembly/candidates/reference/cad/Service-checks.json) gives a ratio of 3.43 with full contact, 3.09 after losing 10% of the bond area and 2.74 after losing 20%. I would check the bond line with coupons and inspect the loaded joint for separation.

With the stiffer glass estimate the 960 mm beam can tolerate just 0.249 mm of support movement. With opposing shims the calculated travel is 0.146 mm, leaving 0.103 mm for seat and shell deformation. Even a rigid support cannot rescue the less stiff 960 mm beam in this screen. The shimmed 720 mm kit needs 0.119 mm against 0.439 mm available at the lower stiffness estimate.

I would test joint movement and seal runout with the same fixture. A strength calculation cannot tell me whether the lip seals will stay dry as the bearing center moves, or whether a deflected pinion will still share load across its tooth width.

## What happens if the equipment space floods?

The current estimate includes 3.247 L of sealed inserts beside the lab and pump space. In a [static main-bay flood](../projects/vessel/assembly/candidates/reference/cad/Service-checks.json), the 960 mm vessel has about 3.60 L of surplus displacement and 28 mm of stern clearance. Without the inserts the surplus falls to 0.35 L and the stern sits 137 mm underwater. Keeping only the starboard inserts still leaves a positive volume balance, but the boat lists nearly 12° and submerges the low aft panel edge by 16 mm.

With both inserts, allowing 5% water uptake and a further kilogram of water retained in the wing leaves 24 mm of stern clearance. Flooding the steering space as well as the main bay exhausts the available volume by 4.46 L. The 720 mm case has 26 mm of stern clearance with internal inserts and about 49 mm when the outside shoulders also provide lift. None of these calculations credits a pump, dynamic recovery or leak detection.

## What stays bonded?

The original [C1 assembly](../projects/vessel/assembly/cad/C1/README.md) uses three solid transverse partitions split on the centreline. A pair of longitudinal rails meets three transverse floor frames. Each rail breaks into four pieces at the frame stations. The printed parts fit the 250 mm build envelope individually. The native model includes the printed joints. The cured bonds and the wall thickness of the outer shell still need to be measured.

![C1 chassis showing bulkheads, transverse floors, rails, tube supports and reserved equipment volumes.](figures/c1-chassis.png)

Serviceable modules bolt to blind insert pads. A locating shoulder will take alignment loads. The mast, stock and ballast joints need internal metal sleeves and captive backing plates so tightening does not compress the plastic indefinitely. The first design places the bridges and pilot holes. The metal load paths and joints still need detailing.

In the C1 volume study I chose the **+275 mm forward bulkhead**, measured from mid-length towards the bow. Giving up 60 mm of equipment length gains 2.59 L of protected volume. The two ends and steering compartment together still displace only 17.74 L at full immersion. That study used a loaded displacement of 19.99 L. The current 960 mm design needs about 25.6 L in fresh water before taking on water. I cannot transfer the older flood margin to that loading.

![H1 flooded spaces, cap plan and cross section through a backed panel joint.](figures/c1-closure.png)

In the integral version, a permanent lid closes the entire lower keel at 171 mm below the construction datum. It protects 6.77 L including the ballast pocket. Three solid 3 mm panels meet on two backing strips. I would bond this assembly before closing the hull, fill the perimeter against the inside skin and glass continuously over the lid and 25 mm up the walls. The planned 1 mm finish leaves 5 mm to the lower limit of the reserved central space. The instrument itself is higher. The sump, sensor openings and all hardware stay above or outside this boundary.

A leak around the lab could flood the equipment bay. I want the ballast cell to stay dry even if I have to remove the instrument entirely. The [stability study](simulation-studies.md#will-it-come-back-upright) depends on that seal. Losing either the keel or steering compartment along with the main bay exhausts the displacement margin in the conservative model. I need to test the individual seals before the [flooding trial](validation-plan.md#what-happens-if-the-main-bay-floods).

The port rail carries a saddle for a 120 × 60 × 65 mm pump envelope. The fit study also reserves a vertical path to the deck. There is no pump or penetration. Before adding one I need a working strainer and pickup, pressure equalization, protection against siphoning during a roll, measured flow at installed lift and a protected electrical supply.

## Where does the science payload go?

I want to be able to change the part of the boat that touches the water. The [F1 fairing](../projects/vessel/assembly/cad/F1/README.md) puts a removable 136 × 44 mm panel on the port side of the keel root. Its small window sits about 84 mm below the estimated upright waterline. The gold block reserves space for a sealed head. Both [commercial optical options](results.md#can-i-fit-the-bloom-sensors) exceed that space, and the [window starts to emerge](simulation-studies.md#will-the-optics-stay-underwater) as port rises. I would use a dummy head here for the first mechanical trial. In the workshop it pulls out sideways. A separate dry tray lifts out through the deck.

![F1 instrument head withdrawn to port, showing the curved gold face and permanent blue receiver.](figures/f1-open.png)

The blue receiver stays sealed with the panel removed. That’s what I need to prove first on the bench. The pocket may fill with water. A permanent wall and sealed cable connection must keep it out of the boat. There is just 3.25 mm between the trial header and the back of the head. I still need a workable electrical connection. The lower rim clears the glass around the keel lid by only 5 mm. A deeper probe needs an independent fairing outside the closed cell.

## What carries the keel loads?

The keel has to support the ballast with the instrument on the bench. I’d carry the glass around the opening into a fixed perimeter and tie that frame into the two floors either side. I’d keep the nose, opposite skin, lower closure and ballast supports continuous. The upright pieces below mark where the reinforcing glass needs to land. I haven’t sized the laminate or proved the joints.

![Upright ties from the fixed surround to two transverse floor frames with the ballast lid below.](figures/f1-support.png)

I would start with four recessed screws in blind inserts. The [attachment study](../projects/vessel/assembly/cad/F1/README.md#attachment-comparison) compares a six-screw layout and a pair of screws with locating pins. The pins let the upper edge peel away under an outward pull. The extra screws lower the peak reaction in the simple model, but add two holes to cover and inspect. I’d try them if the face bows in the first fixture.

## Would I take the entire keel off?

**I want to be able to move one sealed ballast shoe between keels.** That would let me compare different blades without casting another 8 kg insert. I could also lift the hull, blade and shoe separately. Routine lab service should leave both structural joints locked.

![Exploded SolidCraft assembly showing the sealed hull, blue keel blade, orange ballast shoe and green lab.](figures/k1-apart.png)

The [K1 assembly](../projects/vessel/assembly/cad/K1/README.md) closes the hull across the shoulder. Two keys extend down from the hull into closed sockets in the blade. Two more rise from the shoe. Each pair has transverse pins in sealed sleeves. Water can get into the sockets without gaining a path into the boat. I need to prove that on a fixture with the pins removed. The removable tail sits behind the blade, clear of the keys.

![Two floor ties and the blind sockets, transverse pins and dense insert with the outer envelopes hidden.](figures/k1-frame.png)

The upper sockets need to carry about 68 N·m in a trial sideways acceleration of three times gravity on the ballast alone. The lower pair carries about 14 N·m. I would carry bending through the bearing faces into the glass structure, then check how much the pins actually carry as the joints wear.

A second blade, K2, widens the middle sections while keeping the same shoe. Both assemblies clear in CAD. The [mass estimate](sizing.md#how-heavy-are-two-keel-joints) and [flooded comparison](simulation-studies.md#what-changes-with-a-separate-keel) make K1 worth a workshop trial. K0 keeps the integral keel and the same aft lab as a lighter comparison. The [transfer test](validation-plan.md#can-i-transfer-the-ballast) needs to include grit, repeated fitting and a missing lock.

The removable pack and instrument need independent access without disturbing the sealed core or bonded wing. I would start with a low pack position, a repeatable instrument datum and a removable ballast surrogate. Check cable strain, accessible service clearances, full and empty payload states, changing trim and the actual location of the water surface relative to the sensor.

Check steering at full travel and any propulsion opening with the [weed test](validation-plan.md#will-weed-slide-clear). Reweigh the complete assembly and test flotation, sealing, passive righting and retrieval with power removed. I need the actual weight and buoyancy of the glassed wing on the [loaded boat](results.md), including the wiring and radios high on the mast.

---

Continue with [Is a wing worth carrying?](sail-trade.md).
