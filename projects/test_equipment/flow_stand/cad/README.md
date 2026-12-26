# Flow stand | One 6030 prop and a hand-indexed wind head

**For W1F bring-up, use the [flat-floor roof mount](Roof.pdf).** The carton sits directly on the desk. Use a second wheel for the [Calypso Mini](#swap-the-mini-and-w1f). Keep the upright arrangement as a cross-check.

## Roof-mounted W1F

Use pages 22–30 of the workshop guide or the separate nine-page roof PDF. **Skip 02, 03, 09, 10 and 11** for this layout. The cutaway hides the near wall for visibility. Use all four walls during testing.

| Part | Qty | PETG each | P1S time each |
|---|---:|---:|---:|
| [21 inlet frame](projects/21-frame.3mf) · [STL](parts/21-frame.stl) | 2 powered + 1 if open inlet | 33.1 g | 1 h 56 min |
| [22 integrated inlet](projects/22-grid.3mf) · [STL](parts/22-grid.stl) | 1 if using grid | 185.6 g | 13 h 43 min |
| [14 roof wheel](projects/14-roof-wheel.3mf) | 1 | 53.1 g | 2 h 45 min |
| [15 roof beam](projects/15-roof-beam.3mf) | 1 | 32.5 g | 1 h 30 min |
| [16 near](projects/16-near.3mf) and [16 far](projects/16-far.3mf), only with the 6030 | 1 each | 114.4 g | 6 h 43 min |

**Choose the inlet** (Roof pages 8–9). For the open setup print 21 at each end of the lane. For straightened flow replace only the inlet 21 with 22. Its 36 mm passages and frame print as one piece. Skip loose tile 12. Print flat with tabs up. Trim the brim on 21. Use Arachne without a brim for 22. The integrated grid projects 30 mm into the box and opens about 88% of the 200 square lane. Keep both guards installed during powered runs.

**Square both ends before taping the lid.** Set the thin 4 mm rail on the desk, 8 mm rail above. The frame adds 6 mm to the length. Push the two tabs over the outside walls until all four edges touch the flat shoulder. The gap flares from 210 to 213 mm at the tips for a 208 mm carton. On 22 the 198 mm grid leaves 1 mm per side inside. Keep thick overlaps outside the guides. Flatten bulky tape seams or shim loose sides evenly with card. Check the opening is 200 square with equal diagonals (about 283 mm). Tape each tab to its wall without catching the lid. Check for rocking or bowed card before installing a head. For still air tape a 208 square card cap over the opening on the flat front. Remove the cap for airflow. Turn the exit 21 end for end around the vertical axis. Keep the thin edge down. Omit the front frame for the wide contraction.

**Powered setup.** Fit one more 21 at the buffer entrance with its tabs facing the fan. For normal flow tape its flat face to the exit frame. For low speed put the [spacer and 20](projects/20-spreader.3mf) between those faces. Rest the floors on the same level surface. Align the outside edges and seal the perimeter. Never tape the motor support to the duct. Three open frames weigh about 99 g. Two open frames and one integrated inlet weigh about 252 g. To keep both options print three 21 and one 22 in total.

1. Use the same 200 × 200 clear lane, 400 long, with 4 mm card floor and lid. Leave the bottom intact. Use page 4 of the roof PDF at actual size. Cut a 54 mm opening at the lid centre. Transfer the index ticks to the lid and across the beam where it overlaps them. Tape 15 across the outside so both ends rest over the side walls. Centre its 52 mm hole. Insert two standard M3 × 5.7 inserts from above. Secure the lid against lift and movement.
2. Print 14 disc down. Pass bare leads up the hollow post and leave a slack loop above. Seat the adjustable 10 mm ferrule 9 mm into the split socket. Align positive AC with the notch. Use a narrow cable tie over the ferrule, centred about 4–5 mm from the tip. Never squeeze the 3 mm tube. Do not rely on push fit, wires or the fork to retain the head. Add a thin backup sling under the closed housing through both small holes in the disc. Secure it against slipping off. Keep its legs clear of the transducer faces, reflector and acoustic paths.
3. Gravity can pull the sliding reflector off the 29 mm setting fork. Positively retain the fork and secure the sliding hub to the tube at the set gap, for example with a small removable adhesive tack on the non-acoustic hub after adjustment. Check all four quadrants before and after hanging over padding and after a gentle tug. Reject slip, tilt, a loose fork or contact. Use the upright fixture if the gap or head cannot be retained. Check for sling-induced reflections before interpreting differences.
4. Lower the head through the beam and lock 14 to 15 with two M3 × 8 screws. The mounting plane is 216 above the desk. The acoustic centre is 112 below it, at 104 above the desk. Verify the actual centre, lid sag and angle marks. Start with the ESC disconnected. Recalibrate in this orientation and log as ROOF. For still air close and tape the ends and seal the lead and sling passages. Support the head before moving the lid.
5. For powered use substitute the **16 pair** for both 11 brackets throughout the cassette instructions, including page 21. Keep the four 13 blocks, M3 × 25 screws, both guards, clamps, independent restraint, shielding and physical cutoff. Fit the long toes downstream. Keep the bottom edge clear of tape and wires. With only 4 mm nominal clearance under the square 08 plate, check for contact and rocking before power. Never transfer motor load to the roof. The optional 12 honeycomb and bypass still fit. The wide contraction needs a higher centreline and is excluded from this flat-floor arrangement.
6. With positive AC upstream and yaw clockwise from above, keep raw X and negate raw Y once when reducing inverted data. Compute tunnel wind-from as yaw + atan2(+Y, −X) in degrees, wrapped to ±180°. Speed is unchanged. Check zero and a known +90° turn in gentle flow. Do not apply that sign correction to upright data. Only use saddle 04 upright. Use 17 and 18 for a suspended Mini.

## Swap the Mini and W1F

[Roof guide, pages 5–7](Roof.pdf). Use the **Portable Mini** only. Calypso's [manual, sections 3.1, 3.8 and 5](https://www.calypsoinstruments.com/web/content/68427) specifies a 43 mm diameter, 47 mm tall body, ¼″‑20 UNC tripod thread and a side alignment mark. I found no specified engagement depth or inverted measurement validation. Treat this as a bench comparison. Check agreement upright versus inverted before relying on it.

| Print once for the second head | PETG | P1S estimate |
|---|---:|---:|
| [17 indexed wheel](projects/17-mini-wheel.3mf) | 38.1 g | 1 h 17 min |
| [18 tripod stem](projects/18-tripod.3mf) | 28.7 g | 1 h 52 min |
| 19 spacers, only as needed [1](projects/19-shim-1.3mf), [2](projects/19-shim-2.3mf), [4](projects/19-shim-4.3mf), [8 mm](projects/19-shim-8.3mf) | 1.4–6.5 g each | 5–23 min each |

1. Keep beam 15 and the two outer M3 × 8 screws. Add two M3 inserts, two inner socket screws and one short **¼″‑20 UNC tripod screw**. Use a flat-bearing head up to 20 mm across that accepts a long straight driver through the 22 mm bore. Check the actual screw, including any folding ring. Use a different screw if it cannot pass freely.
2. Measure d from the Mini's threaded mounting face to the middle of its open acoustic gap. The shared wheel underside sits 112 mm above the target. Stem 18 drops 80 mm. Choose **19 stack = 32 mm − d**, rounded to the nearest millimetre. Available range is 0–15 mm. If outside this range change stem length before printing. With d = 24 mm, use the 8 mm ring. This is an example. Check both gap heights with a ruler after mounting.
3. Print 18 tripod face down, fit inserts into its top flange, then sandwich any rings between 17 and 18. The **inner** M3 screw pair is 32 mm apart. Allow 3.2 mm for the disc plus the ring stack plus 4–5 mm engagement. For an 8 mm ring use M3 × 16. These stay installed.
4. Measure the ¼″ screw projection beyond the 3.2 mm seat. Check usable thread engagement and leave clearance to the blind end. Use a suitable flat washer **under the screw head inside the stem** or change screw if needed. Never force threads or rely on bottoming to lock the sensor. Align the Mini mark with the wheel notch while tightening. Add a witness mark against rotation. Secure an independent fine sling under the closed housing via the two 3 mm holes in 17, clear of the acoustic paths. Keep its envelope within Ø50 and test retention above padding. Cover the driver bore with tape. If retention or engagement is uncertain, use 04 upright.
5. With power isolated and the fan stopped, hold the wheel, remove only the **outer** M3 × 8 pair 100 mm apart, lift out and park on spare card with a 54 mm hole cut over a box at least 160 mm deep. Leave W1F connected with slack. Lower the other complete head, align the notch at the same external yaw, secure both screws and switch the ESP32 panel's head selection. A full swap leaves the beam, tape, lid, inlet and fan untouched.
6. Use Mini apparent wind relative to its own mark. Check how the app handles inversion. With fixed upstream wind, a clockwise +90° turn viewed from above should give about +90° on an uncorrected inverted unit. For that case tunnel wind-from is yaw minus the raw angle, wrapped to ±180°. If the app already gives 270°, use yaw plus the reported angle. Verify at zero and both quarter turns. Keep raw values. Avoid phone compass or true-wind corrections. Repeat Mini → W1F → Mini at matched settings. Different stem shapes and the sling can bias the result.

## Upright comparison build

[Open the illustrated workshop guide](Workshop.pdf) · [Print sheets only](Templates.pdf)

The first eight PDF pages are annotated Blender renders. Page 1 shows the working footprint, pages 2–3 the simple box, pages 4–5 the floor and cable, page 6 the cutaway, page 7 the rear mount and page 8 the optional printed honeycomb. Sheet numbers below refer to the print set, which starts on page 9 of the illustrated guide.

**Start with [wheel 03](projects/03-wheel.3mf), two [trestles 09](projects/09-trestle.3mf) and [sheet 1](Templates.pdf).** Check the 50 mm line at actual size on landscape US Letter. The basic stand uses 129 g PETG, a carton, tape and the electronics. The powered build adds a direct-to-desk sensor pedestal and two clamp brackets. No timber or separate baseboard.

**Use the revised fan joint on page 21.** Print [one backing block 13](projects/13-backing.3mf) first. Each bracket takes two blocks. Old bracket prints and their M3 × 10 mount screws are incompatible with this joint. See the [FDM review](DFM.md) before starting long jobs.

## What touches the desk?

- **Box.** Tape the long flat tops of two 09 trestles across the underside, centred 28 mm from each end. Feet down. Secure the feet against sliding. The box occupies about 400 × 208 mm. Add two more under the buffer, at its inlet seam and 30 mm before its exit. The 40 mm supports plus a 4 mm cardboard floor put the duct centre 144 mm above the desk. Shim with card as needed.
- **Fan.** Face the open intake looking toward the fan. The two 11 brackets clamp to the same desk edge at the exhaust end. Put their long toes downstream. The illustrated low-speed arrangement takes about 900 × 236 mm before clamps, shielding, controls and clearance. The renders show unpowered assemblies with simplified fittings.
- **Separate honeycomb option for 21 only.** Skip this step with 22. Print one [12](projects/12-honeycomb.3mf) flat, passages vertical. The 198 × 198 × 36 mm tile fits a 200 mm square inlet with 1 mm per side. Slide it through 21 to the card mouth, 6 mm behind the frame face, centre with card shims and capture both faces around the rim with taped card stops. Check it cannot slide downstream. The 16 mm pitch, 0.55 mm walls and 1.5 mm rim give about 90% open area. Keep both round fan guards. Compare with and without the tile at the same command. No measured improvement is assumed. Four tiles in a 2 × 2 array with a supported centre seam fit the optional 400 mm inlet, but cost about 653 g. Start with one.

## First session

1. **Use a box you have.** Aim for about 200 × 200 inside and 400 long. Orient the flaps at the two ends. If needed cut a top access flap on three sides. No box handy? Sheet 2 shows how to tape three 200 × 400 rectangles into a U. Trace a lid and two end caps from the assembled box. Tape one long lid edge as a hinge.
2. **Make one hole.** Use sheet 1 to mark the floor centre, 18 mm cable hole and clock marks outside the wheel. Mark the inlet end 0°. Support the box on two 09 trestles. Thread the loose wire ends through 03 and the hole before attaching connectors. Leave slack below. Centre the disc and tape its rim down at four points. Align the notch with 0°. [Fit the W1F ferrule](#fit-either-head). Check that it cannot tip.
3. **Close the flaps.** Seal the cable exit and seams with tape. With the ESC unplugged use the [ESP32 bench firmware](../firmware/README.md) and W1F logging. Keep the electronics outside. Let the sensor settle, save 30 seconds of raw readings and check both velocity components and frame status. Save the CSV before resetting.
4. **Open both ends.** A separate guarded household fan on low blowing into the box is enough to check response. Stop the fan before touching the fixture. Turn the disc 90° clockwise, retape and repeat. Look for the dominant component to change axes. Stop here if the goal is simply to confirm the head responds. Use the bolted mount below for repeated sweeps or any 6030 run.

| Next question | Add only this | Workshop sheets |
|---|---|---|
| Does it agree roughly with the Calypso? | [Saddle 04](projects/04-saddle.3mf), swap heads | 2 |
| Can I repeat yaw settings? | Station 10, two inserts and two M3 × 8 screws | 1–2 |
| Can I control the single 6030? | Locks, independently mounted guarded cassette, 200 long buffer and round mask | 2–4, 8 |
| Can I turn down the airflow? | Two vents, folded card covers and removable 94 long spacer with printed plate 20 | 5–7 |
| Is the inlet causing inconsistent results? | Try the curved inlet and conditioning only then | 9–12 |

[Workshop PDF](Workshop.pdf) · [Web panel preview](../firmware/panel.html) · [Controller setup and logging](../firmware/README.md)

**Before using a 6030.** The printed cassette is an unqualified experiment. Its screens restrict contact. They have no demonstrated ability to arrest a broken blade or a released motor. Use independent fragment shielding, an exclusion area and a remotely accessible physical motor power disconnect. The cardboard carries no motor load. If a suitably protected test space is unavailable, use the household fan and the controller's bench build.

## Print list by part number

Use the saved [Bambu Studio projects](projects) or the [STLs](parts) in mm. Use the quantities below and choose one motor pattern. Each project contains one part, oriented for printing, without machine code. The times and masses are Bambu Studio estimates, including the brim and excluding failures.

| Part ID | Part | Qty | PETG per print | Approx. time each |
|---|---|---:|---:|---:|
| 01 | [Fit coupon](projects/01-coupon.3mf) | 1 | 8.1 g | 29 min |
| 02 | [Legacy base, superseded by 10](projects/02-base.3mf) | 0 | 13.6 g | 41 min |
| 03 | [Wheel with hollow post](projects/03-wheel.3mf) | 1 | 51.3 g | 2 h 31 min |
| 04 | [Calypso saddle](projects/04-saddle.3mf) | 1 | 8.7 g | 29 min |
| 05 | [Finger grille](projects/05-grille.3mf) | 2 | 58.5 g | 4 h 09 min |
| 06 | [Inlet sleeve](projects/06-inlet.3mf) | 1 | 111.3 g | 8 h 22 min |
| 07 | [Outlet sleeve](projects/07-outlet.3mf) | 1 | 50.5 g | 3 h 47 min |
| 08 | Motor bridge, choose [16 × 16](projects/08-motor-16x16.3mf), [16 × 19](projects/08-motor-16x19.3mf) or [19 × 19](projects/08-motor-19x19.3mf) | 1 | 88.2 g | 3 h 54 min |
| 09 | [Box trestle](projects/09-trestle.3mf) | 2 + 2 with buffer | 38.8 g | 2 h 56 min |
| 10 | [Sensor pedestal](projects/10-station.3mf) | 1 for locks | 33.7 g | 1 h 59 min |
| 11 | [Near bracket](projects/11-near.3mf) and [far bracket](projects/11-far.3mf) | 1 each | 142.9 g each | 8 h 23 min each |
| 12 | [Hexagonal straightener](projects/12-honeycomb.3mf) | 1 optional | 163.2 g | 12 h 52 min |
| 13 | [Rear insert block](projects/13-backing.3mf) | 4 | 2.49 g | 12 min |
| 20 | [Four-hole plate](projects/20-spreader.3mf) · [STL](parts/20-spreader.stl) | 1 for low speed | 75.8 g | 2 h 58 min |

The box with the wheel, two trestles and honeycomb uses about **292 g**. The full powered layout with four trestles, wheel, pedestal, cassette, brackets and one tile is about **1,066 g** before coupon and saddle. Allow more than one 1 kg spool with the grid. Without it the powered build takes about 903 g. These upright estimates exclude frames. Add 33 g per open frame or replace the loose tile with 22. Add 76 g to either figure for low-speed plate 20. Print both handed brackets. All parts are saved in bed orientation.

P1S, standard 0.4 mm nozzle, Generic PETG, 0.20 mm layers, four wall loops, five top and bottom layers, 25% gyroid, 4 mm outer brim, supports off. For 20, 21 and 22 use [the lighter profile](DFM.md#duct-print-comparison) with two walls, three top and bottom layers, 1 mm minimum top thickness and 10% gyroid. Print one 21 first and check flatness and tab flex before repeating it. On 08, 11 and 16 use six wall loops and 40% gyroid. On 13 use twelve wall loops. For 12 and 22 use Arachne and no brim as saved. Inspect the thin walls in Preview. Open as projects and confirm nozzle and plate settings. The CLI logged error 3207 about nozzle volume type while loading profiles, but all 29 projects sliced and the proof headers identify Standard nozzle volume. Verify ribs, insert walls and first layers in Preview. From small to large the coupon checks 3.4 clearance, 4.0 insert pilot, 10.3 ferrule socket and 16.4 saddle socket. Check screw slip, shrinkage and insert pullout before larger prints. Deburr all edges. Reject warped or delaminated parts.

## Supplies for the full 6030 setup

- Corrugated boxes, card, tape, two desk clamps, a soft air seal and independent motor restraint. Save thin bendable card for the optional inlet.
- **22 M3 inserts** plus a spare for the coupon. The pilot assumes [CNC Kitchen standard M3 × 5.7](https://cnckitchen.com/s/CNCKitchen_Heat-Set-Insert-Dimensions-and-Design-Guidelines.pdf#page=2). The 4.0 mm bore differs from the VORON type. Install square and flush while parts are loose, well away from battery and motor. Keep molten plastic clear of the thread. Check the bottom of the screw hole after cooling.
- **Two M3 × 8** socket screws for the wheel, **16 M3 × 10** for the sleeves and grilles, **four M3 × 25** for the bracket joints. Four motor screws to suit actual engagement. Use flat bearing faces.
- One FPV outrunner with compatible mount, matched prop nut or hub, one undamaged 6030, one compatible DShot ESC, a suitable supply and connectors, a fuse and a **DC-rated, load-breaking cutoff** at the operator location. Pick ratings from the actual motor/prop/ESC combination, including cable current. Use the manufacturer's published combination. KV, cell count, RPM limit, screw depth and current are unknown. The command ceiling cannot establish these limits.
- USB-powered classic ESP32, a wired normally-open enable switch or jumper, leads, separate regulated 5 V W1F supply and the Calypso. Keep the electronics outside the airflow.

## Bolt the wheel for repeated sweeps and 6030 runs

For 10, replace the centre cable hole with a **126 × 22 mm slot**, long direction across the lane. Use the rectangular outline on sheet 1. Seat two inserts in the 4 mm pilots on the flat face of 10. Turn the feet down and bring that face through the slot until flush with the inside floor. Tape around the joint and secure the feet to the desk. Match the 44 mm pedestal height by shimming the trestles or pedestal if needed. The cardboard carries no screw preload.

Route the lead down the centre, turn toward the inlet before taking it sideways around a leg. Attach 03 directly to 10 with two M3 × 8 screws. Check the nominal 4.8 mm engagement. Isolate motor power and wait for rest before removing both screws and moving to another 30° position.

## Fit either head

- **W1F** uses the [adjustable lower ferrule](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/wind/cad/W1E/Mechanical.md), Ø10 × 10. Shim the ferrule to a close push fit and secure with removable adhesive on the ferrule only. Its bottom seats 63 mm above the disc. With the 29 mm reflector spacing the nominal acoustic midplane is 63 + 51.5 − 14.5 = 100 mm above the disc, about 103 mm above the floor. Confirm with a ruler. Retain the fork and prevent tilt. Do not grip the Ø3 tube. The fixed production foot would need a different adapter.
- **Calypso Portable Mini** replaces W1F. Seat 04 over the Ø16 post, broad flat face up. Secure 04 against twisting. The landing is 76.4 mm above the disc. Verify the gap height rather than assuming the centre of the case. If available, use the [standard quarter-inch tripod fixing](https://www.calypsoinstruments.com/web/content/693612) through the 7 mm hole before fitting the saddle. Check thread depth, head clearance and seating. Otherwise secure with a firm removable tape cradle around the closed base only. Tug-test with power isolated. An M3 screw does not fit the tripod thread.

## Add the single fan in stages

For a short setup choose 21 or 22 at the inlet and join the 200 long buffer to the lane with two open frames. Trace its end for a mask and use sheet 8 for the round cut. Support the fan separately as described below. With the 400 lane, buffer and cassette this is about **748 mm** plus the soft joint. The removable low-speed insert brings it to **843 mm**. Cut the vents using sheet 6 and install printed plate 20 using sheet 7. Use the same full-size side template twice, always pointing the arrow downstream. For the first low-speed trial remove both covers completely.

The [simulation](Airflow.md) assumes a conditioned inlet and nominal centred station. The short box has an abrupt entrance and the wheel stands 3.2 mm proud. Use it for relative changes. The simulator's speed and uniformity numbers do not apply directly.

### Optional inlet for the longer tunnel

Keep the clear test section at 200 × 200 mm. For every square box with inside width W, measured sheet thickness t and length L, cut two W × L pieces and two (W + 2t) × L pieces. Allow for the floor stack underneath. The inlet is W400 × L260, the sensor lane W200 × L400 and the exhaust buffer W200 × L200. Add a 380 long contraction between the inlet and test lane. Total axial length including the fan is about 1.37 m, plus the soft joint and clearance. Raise the duct and fan independently to a common centreline.

Butt and tape the three half-patterns, trace twice about the orange line with no fold, then cut four panels. Each developed wall is 395.35 mm long. Use temporary square forms of inside width 400, 368.75, 300, 231.25 and 200 at axial stations 0, 95, 190, 285 and 380. Remove forms after fixing the curved panels and external ribs. Keep seams and loose tape out of the air path. End the buffer with a stiff square mask with Ø174 clear opening, sealed to the grille perimeter. Leave room for screw heads. Keep the inlet clear of recirculated exhaust.

## Three configurations from one lane

For the longer layout keep the two ends of the 400 mm lane detachable with external tape collars. Retain the roof, deck and centred head when separating the lane. All dimensions below are mm. Use card, tape and one printed plate 20. **Isolate motor power and wait for a complete stop before touching the stand or changing either opening.**

| Mode | Air path in order | Side covers |
|---|---|---|
| Normal | Inlet → contraction → lane → buffer → guarded fan | Both sealed |
| Low speed | Inlet → contraction → lane → exit frame → 94 spacer → four-hole plate → buffer → guarded fan | Equal openings, start at 120 |
| Still air | Solid cap → detached lane → solid cap | Fan and buffer physically separate |

1. **Buffer.** Before assembly cut a centred window in each opposite vertical wall, 120 along the flow and 140 high. Leave 40 at each end and 30 above and below. Reinforce the outside edges with scrap strips. Leave both intakes clear of supports, shielding obstructions and exhaust. Keep both fan guards in place.
2. **Covers.** Cut two 150 × 170 cards. With 15 overlap all round, mark 0, 30, 60, 90 and 120 from each window's downstream edge toward the lane. Expose the downstream portion by folding the fan end of each cover back at the chosen mark. Tape down the fold and seal the covered edges externally. Remove covers entirely for 120. Recheck both clear widths. No loose flaps or tape tails.
3. **Low-speed insert.** Make another W200 box of length 94. With the 6 mm exit frame this gives 100. Trim an existing 100 spacer by 6 if adding that frame. Print [20](projects/20-spreader.3mf) flat with the ribs up. Fit its raised 196 mm rim inside the downstream end of the spacer. The flat face points toward the fan. Slip the outside tabs over the side walls while the rim goes inside. Tape the bare end of the spacer to the lane exit frame. Butt the buffer frame against the flat face and seal all seams. The joint adds 1.2 mm to the length. The plate sits 300 downstream of the head. Allow about 1.47 m overall plus joints and clearance. Reposition the upstream duct as a unit to keep the fan support independent. Remove the entire insert for normal operation.
4. **Still air.** Disconnect the ESC and motor supply. Remove the inlet assembly and everything downstream of the lane. Trace two solid end caps to the lane's outside dimensions and tape around all edges. Seal roof seams, post clearance and cable exits without loading the head. Keep the ESP32, regulator and other heat sources outside. Use the [bench build](../firmware/README.md) with the motor disconnected. Let temperature and successive vector averages settle. Save uncorrected readings before zeroing. Compare repeated 90 s blocks, recording mean X/Y, 95th percentile speed, rejected frames and temperature. Direction at zero is undefined. Rotate the head 180° between sealed runs and resettle to help distinguish room-fixed convection from sensor offset. The caps exclude drafts but cannot eliminate internal convection or acoustic reflections.
5. **Return to flow.** Account for both solid caps outside the tunnel, check every opening and joint, secure the roof and repeat the controller safety checks. Never run against a solid cap. Record mode, clear openings and measured RPM with each log. The web panel cannot sense those settings.

See the [low-speed sweep and measurement limits](Airflow.md#low-speed-bypass) before selecting a setting.

## Assemble the cassette on a rigid fixture

1. Measure adjacent motor-hole pitches with calipers. Select one 08. Its four Ø3.4 holes surround a Ø10 shaft relief. Check bell clearance, rear protrusion, screw-head clearance and motor seating against the actual motor. A 16 × 19 can be rotated 90°. Reject mismatches. Do not drill slots into the arms.
2. Fit **one M3 insert in the top face of each of four 13 blocks**. Keep their opposite faces flat. The two 11 brackets have unthreaded clearance holes with peaked roofs. Put the flat outside faces outwards and long toes downstream. Pass four M3 × 25 from the inlet side of 08 through its ±87 mm corner holes, then through 11 and into the blocks with inserts facing the exhaust. Hold each block square and start all four screws loosely. See the section on page 21. Seat evenly on a flat desk. Reject rocking, bow or gaps. Put the toe ends about 5 mm inboard. Independently clamp each flat rear pad, keeping the contact within the checked 30 mm square and clear of the rib. Add a separate mechanical restraint for the motor mount outside the prop sweep. These prints have no demonstrated load or fatigue rating. Use the separate guarded fan if secure retention, shielding or clearance is uncertain.
3. Seat the motor against the **inlet** face of 08, shaft toward incoming air. Install four socket screws from behind. The bridge is 4.4 mm thick. Subtract that thickness and any washers from screw length to determine protrusion. Check with the motor maker and inspect that no screw reaches a winding. Lead the three phase wires along a stationary arm, restrained tight to the arm and away from the bell and blade path. Route to the rear through a gap between arms and through the rear grille before adding connectors. Do not cut grille ribs. Keep ESC cooling unobstructed.
4. Install the sleeves on opposite faces of 08. The **80 mm inlet sleeve** takes four screws from behind at the diagonal holes. The **36 mm outlet sleeve** takes four screws from the front at the cardinal holes. Both sets lie on a 190 mm pitch circle. The heads sit outside the opposing sleeve wall. Fit a grille at each open end using the four holes that match that sleeve. The flat bed faces point outward. The central plate is the only square face. Seal the inlet mask around its circular grille.
5. Perform electrical and loss-of-link checks **without a propeller**. Then isolate power and remove the inlet grille to fit the matched prop and its correct retention hardware. Air must move from the test lane toward the rear grille. Check the blade orientation against the manufacturer's rotation marking. Reverse direction only with power isolated and the prop removed for testing. Hand-turn through a complete revolution, check axial clearance to the mount, wiring and both guards, then refit the grille. Do not run if there is wobble, poor retention, rubbing or uncertainty about clearance.
6. Set up independent shielding and remote power isolation before any rotation. Keep everyone away from the plane of rotation and clear of inlet and exhaust. Use [propeller manufacturer safety guidance](https://www.apcprop.com/technical-information/safety-concerns/) and the limits for the actual prop. Start at the lowest verified stable command in short attended runs. Stop on unexpected sound, vibration, heating, movement, smell or unreliable startup. Open the physical cutoff and wait for a full stop before every touch, including angle changes. Inspect the printed motor plate for softening, creep, cracks and loose inserts after the first short runs. Do not operate unattended.

## What has been checked

[Geometry results](geometry.json) cover closed meshes, nominal stack overlap, sleeve screw heads, the saddle, all twelve disc positions and a Ø152.4 × 20 test envelope centred 30 mm ahead of the motor plate. The Ø174 bore gives 10.8 mm **nominal radial clearance**, before print error, shaft offset or flex. The grid has approximately 7.4 mm clear cells and 68% projected open area. There is no impact, strength, heat, overspeed or flow qualification. Four screw holes are unused on each grille.

[Desk geometry checks](desk.json) cover closed prints, both handed brackets, all three 08 variants, the prop envelope, insert locations and pedestal. The honeycomb and simplified desk layout are outside the earlier conditioned tunnel estimates.

The [slicer results](slicing.json) record project and STL hashes. To reproduce, run the following from the repository root. The slicing step uses the installed Windows Bambu Studio and the local M1-D profile exports in build/analysis/mast/crossing. Existing 3MF projects are self-contained.

~~~sh
uv run --no-project --with manifold3d==3.3.2 --with trimesh==4.9.0 --with numpy==2.3.3 python -m projects.test_equipment.flow_stand.analysis.stand_parts
uv run --no-project --with manifold3d==3.3.2 --with trimesh==4.9.0 --with numpy==2.3.3 python -m projects.test_equipment.flow_stand.analysis.stand_desk
uv run --no-project --with manifold3d==3.3.2 --with trimesh==4.9.0 --with numpy==2.3.3 python -m projects.test_equipment.flow_stand.analysis.stand_swap
uv run --no-project --with manifold3d==3.3.2 --with trimesh==4.9.0 --with numpy==2.3.3 --with networkx --with scipy python -m projects.test_equipment.flow_stand.analysis.stand_plate
uv run --no-project --python 3.11 --with bpy==4.5.3 python -m projects.test_equipment.flow_stand.analysis.stand_views
uv run --no-project --with reportlab==4.4.9 --with pypdf python -m projects.test_equipment.flow_stand.analysis.stand_guide
uv run python -m projects.test_equipment.flow_stand.analysis.stand_slice
uv run python -m projects.test_equipment.flow_stand.analysis.stand_dfm
~~~

For a later S1 drive, retain the roof and centreline, then adapt the floor to the spindle. Replace the fixed strip and disc with the [independently supported hollow spindle and offset belt](../analysis/Flow-stand.md). Do not drive this clamped disc. S1 remains outside this build.
