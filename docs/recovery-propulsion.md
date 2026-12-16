# Optional propulsion and recovery

[Science mission](index.md) · [Gorge archive](archive.md)

## When does propulsion help the measurement?

The core provides an ESC interface. My first comparison adds one motor for assisted sailing or return. That arrangement depends on steering, energy and control. It cannot establish recovery from a failed rudder, inverted hull or dead battery. Keep a separate retrieval plan for those cases.

Compare matched visits under sail and with assistance. Record upstream progress, extra accepted observations, disturbance at the instrument, watt-hours and the remaining safe return margin. The [SC-01 budget](energy.md) charges for the motor even if an attempted visit fails. A local motor cutoff remains independent of software.

## Archived passage study

<details>
<summary>Historical configurations, calculations and engineering references</summary>

The [Gorge baseline](archive.md) below retains its original study assumptions. References to a current candidate, required voyage or qualification apply within that historical context only. Use the [SC-01 register](requirements.md) for the active mission.

**OOSEM:** Candidate physical architectures · [Current assessment](current-assessment.md)

Every team needs a recovery means. NR-01 assigns retrieval to team members with a kayak; IC-01 selects onboard shore recovery. For that onboard installation, should I use water propellers or an air propeller? This [preliminary-design trade](current-assessment.md#virtual-design) starts with resistance, weed exposure and the energy reserve, and should lead to an installed comparison of the two concepts. The motor is for testing and recovery, not the qualifying sailing attempt.

I will compare both installations against the same recovery task: the same current, windage, distance and usable battery energy, including a reversal or calm after launch. A motor-assisted recovery ends qualification for the sailing attempt.

IC-01's [selected recovery installation](../models/configurations/installation-recovery.sysml) uses four Blue Robotics T200 thrusters in opposed port/starboard pairs. Two operate in the immersed orientation. Differential thrust supplies steering without depending on the main rudder after primary failure or inversion. The opposite pair, its ESCs and all mounting hardware remain installed mass.

The combined active-pair estimate is **100 W**, with a **120 W peak cap** that requires current sensing and hardware inhibition. The manufacturer’s full-throttle thrust must not be assigned to this lower-power operating point. Upright/inverted speed targets remain **1.5 / 0.5 m/s**, with no installed evidence that this selection achieves either target.

A separate C6490 processor, camera banks, MAX-M10S/attitude navigation and isolated support supply the independent path. Shared radio and signal loads transfer to the recovery bank and are counted once. The selected essential-load estimate is **24.57 W**; the independent **250.56 Wh** pack includes its own protection and enclosure. The [native budget assessment](../models/analyses/installed-equipment.sysml) evaluates the complete peak and planning energy demand.

| Recovery-only contribution | Selected estimate |
| --- | ---: |
| Four T200 thrusters, manufacturer air mass | 1.708 kg |
| Four Basic ESC R3 units plus cutoff/current hardware | 0.145 kg |
| Brackets, guards and sealed penetrations | 0.600 kg |
| Independent processor, navigation and optical assemblies | 0.767 kg |
| Dedicated supply/isolation, enclosure and harness | 0.350 kg |
| Independent protected pack | 1.420 kg |
| Total omitted from NR-01 | 4.990 kg |

The [source register](../evidence/sensing/2026-11-29-installation/sources.json) separates manufacturer values from custom hardware estimates. This is the selected engineering baseline, not a conclusion that the four-thruster layout is the lightest or best solution. Mounting clearance, immersion, sailing drag, fouling and cold-start takeover remain unresolved physical questions. An air-propeller alternative remains worth comparing on the same mission task:

| Question | Water propeller | Air propeller |
| --- | --- | --- |
| Installed thrust and energy | Test with actual immersion, inflow and guards | Test with actual duct/guard and boat windage |
| Vegetation | Rotor, shaft and guard may foul | Upright rotor avoids submerged weeds; hull and appendages still encounter them |
| Capsized operation | Establish whether rotor, intake and steering remain usable | Establish whether immersion disables the rotor or demands another arrangement |
| Sailing penalty | Appendage drag, sealing and installation volume | Windage, elevated mass, rig clearance and guarding |
| Casualty independence | Prove power, command and steering isolation | Prove the same independence, including wet restart |

## Measure the complete installation

I will start by towing the hull to measure the force needed at the recovery speeds. Each complete guarded drive then needs thrust, electrical power and temperature measurements, followed by maneuvering tests upright and inverted. The [native analysis](../models/analyses/recovery-propulsion-trade.sysml) estimates reserve demand from illustrative inputs to help plan those tests.

The same weed trials must include contact, shutdown, clearing and restart. An air rotor may avoid submerged vegetation while upright, but it does not protect the hull, keel or rudder from fouling. Fault tests must also establish that recovery still starts, observes and steers after the primary path loses power or control.

Finally I will include the installation's sailing drag or windage, rig clearance, mass, guarding, corrosion, servicing and handling. Those results connect the [recovery and reserve requirements](requirements/requirements-energy.md#recovery-propulsion-and-reserves) and [weed requirement](requirements/requirements-environment.md#weed-tolerance) to an actual equipment choice.

Actual propeller data and installed measurements will determine whether to retain the selected water-thruster installation or choose an alternative. The [source notes](../models/evidence/sources.sysml) retain the prior research and comparison rationale; [energy accounting](energy.md) and [recovery analysis](structures-and-recovery.md) explain how that choice affects the rest of the boat.

The [simulation studies](simulation-studies.md#carry-recovery-through-the-voyage) connect this component trade to position-dependent recovery authority and energy reserve.

The [synthetic recovery cases](../models/vehicle/verification/regression/integrated/recovery.sysml)
exercise a blocked approach and a choice between two approaches using delivered
backup observations. Separate [mission cases](../models/vehicle/verification/regression/integrated/mission.sysml)
check battery isolation after power loss, steering loss and capsize, standby
withdrawal during sailing, an empty bank and a common-cause failure. Their small
synthetic battery and site geometries isolate these questions; they do not replace
IC-01's allocation or approve an actual shore approach. Physical independence still
requires fault injection on the installed power, sensing, control and thrust paths.

**Next:** [Seeing hazards early enough to act](encounter-feasibility.md) · [Series guide](index.md)

</details>
