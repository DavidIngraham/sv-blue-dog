# W1F cardboard flow stand and rotary base

**Use the [temporary hand-indexed build](../cad/README.md) for the ESP32 stand.** The bearing and belt parts below are an optional S1 conversion. Its dial differs from the clamped wheel. Use the [workshop sheets](../cad/Workshop.pdf) for the current build.

This is a workshop concept for the [desktop comparator](flow_stand.html). Start with the rotary base and a downstream guarded fan. Use the Calypso to map the flow before adding screens or committing to a blower. [Full-size patterns](Flow-stand.pdf) use landscape US Letter at 100%. Verify the 100 mm scale and the dial diameter in both directions.

## Cut list

Dimensions are in mm. Keep inside surfaces flush. For the rectangular boxes, let t be measured wall thickness. Two opposite walls overlap the ends of the other two.

| Part | Stock | Cut |
| --- | --- | --- |
| Inlet chamber | Reused corrugated box | Two 400 × 260 and two (400 + 2t) × 260 |
| Contraction | Thin smooth card, about 0.5–1 mm | Four 400 × 396 blanks trimmed with the pattern |
| Test section | Corrugated card, removable roof | Two 200 × 400 sides and two (200 + 2t) × 400 top and bottom |
| Stiffeners | Laminated corrugated offcuts | External square collars at the 400 and 200 openings and along the test section |
| Screens | Removable mesh in card frames | Two 400 clear squares with outer allowance for fastening |
| Straightener | Paper cells or bundled straws | 400 square by about 45 deep, roughly 6 across each cell |
| Exhaust | Card to suit actual fan | Allow about 200 length plus vibration isolation and a separate fan support |
| Base | Scrap flat plywood | About 300 × 300 beneath the tunnel, with independent supports for the bearings and fan |
| Angle wheel | Rigid sheet | One 130 diameter disc, 12 mm nominal centre, 12 pin positions on 100 pitch circle |

Join pages 1–3 at the teal lines with no overlap. Trace the half-pattern twice about the orange centreline. Leave that line uncreased. Gently pre-bend each panel along its length. Tape the four matching curved edges together on the outside over temporary square forms. The internal width at 0, 95, 190, 285 and 380 mm **axial** stations is 400, 368.75, 300, 231.25 and 200 mm respectively. Take the forms out after fitting external ribs. The panels are developed along the curved wall. Their combined surface area is about 0.474 m². Save the offcuts for corner gussets.

Use a removable base. Seal the annular floor opening with a close stationary clearance ring. Keep the rotating stem free. Put the shaft centre 200 mm down the test section, 100 mm from each side, with the sensing gap centred 100 mm above the floor. Provide height adjustment for both heads. Map the centre region again after changing a screen, wall or head support.

## Print only the interfaces

Print a small bore and clamp coupon first. Candidate PETG parts are a two-bearing cartridge, split spindle hub, ferrule clamp, Calypso tripod adapter, pointer and removable pin guide. Keep tapped metal inserts or nuts out of the airflow. Retain the sensor mechanically and give its leads strain relief. Use sheet for the wheel and a real shaft and bearings. Confirm available tube, bearing dimensions, tripod thread and cable clearance before detailing the printed parts.

A trial stack from the top down

1. [Adjustable W1 head](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/wind/cad/W1E/Mechanical.md) held on its 10 × 10 ferrule only, or Portable Mini on its own keyed threaded adapter. Leave access to the fork. Keep the 3 mm centre tube unloaded by the clamp.
2. Hollow 12 OD × 8 ID shaft, passing through two matching bearings on a rigid bridge about 40 mm apart. Fit collars to control axial motion and support the weight. Pass bare W1F leads through the bore before terminating them. Keep a service loop below.
3. Angle disc below the lower bearing on a clamping hub. Set 0° with a physical alignment bar. Drill the index holes together with a fixed guide or transfer the pattern. At a 50 mm radius, 0.44 mm tangential error is about 0.5°. Measure actual repeatability in both directions.
4. Optional belt plane below the disc. Put the [S1](../../../vessel/actuation/servo/cad/README.md) output parallel to the shaft. Locate the shaft axes 80 mm apart, with a few mm of tension adjustment. Two equal 40-tooth, 2 mm pitch pulleys give 240 mm pitch length. Use an 8 mm drive bore and 12 mm driven bore. Choose a hub that leaves the cable passage clear. The S1 axis sits 17 mm off its board centre. Mount its housing independently with the motor facing away from the turntable axis. Check exposed shaft length, side load, complete belt clearance and guard before powered use.
5. Cover the transmission. Remove the manual pin for powered motion. Route the cable so it cannot wind into the belt. Index from −165° to +165° in 30° steps with the zero datum offset 15° for the desired headings. Reverse the sequence to unwind. Check clear travel before each run. Independent stops, travel limits and loss-of-command disable are needed before unattended operation.

The S1 drive is a future option. Its gear train and electrical routing remain open. Measure dial angle before and after settling with the drive disabled. If cable spring or wind moves the head, add a mechanical holding feature. The S1 shaft encoder alone cannot detect belt slip. Check the [bench capture procedure](../../../vessel/sensors/wind/firmware/README.md) with drive electronics off, then repeat with servo electronics on. Keep drive power outside the W1F current measurement.

The [pattern generator](flow_pattern.py) uses Python and ReportLab. It produces paper templates only. No bearing fit, print fit, servo travel, airflow uniformity or load capacity has been physically verified.
