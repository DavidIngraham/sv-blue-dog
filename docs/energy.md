# Power and energy for repeated visits

[Science mission](index.md) · [Gorge archive](archive.md)

## How many visits can one charge support?

The [SC-01 study](../models/science/budget.sysml) asks for four visits per day over 14 days. A 10 W instrument runs for five minutes at each visit. Those provisional settings give 56 scheduled opportunities. The instrument alone consumes about 3.33 Wh per day before warmup and maintenance.

The [wet-lab comparison](results.md#which-wet-lab-goes-on-the-boat) uses the same provisional 1 kg and 3.33 Wh per day for one installed module. Include mounting hardware, cables and retained water in the mass. Compare daily energy at the battery, including conversion, standby, warmup, flow and cleaning. For example, even a 0.45 W continuous load draws 10.8 Wh per day before conversion. A lab that exceeds the allowance needs a revised campaign budget. The 10 W example sets no connector or inrush rating.

A removable 4S8P pack is a sizing probe. Its 501.12 Wh nameplate gives 350.78 Wh at the assumed 70% usable fraction. Ring-fencing 20% of that usable amount leaves **280.63 Wh** for planned work. Each actual leg also needs a conservative return estimate.

| Case | Daily load | 14-day demand | Shortfall against one deployment |
| --- | ---: | ---: | ---: |
| Sailing | 59.71 Wh | 835.89 Wh | 555.27 Wh |
| Add 40 W of motor assistance for 30 minutes per day | 79.71 Wh | 1,115.89 Wh | 835.27 Wh |

Even perfect scheduling would require at least three full pack allocations under sail or four with that assistance, with very little margin. These are lower bounds. No credit is taken for a dock or solar panel. Signaling, payload warmup, bulk transfers, pack overhead, rotary losses and survival demand still need measurements. The screen cannot prove peak capability, a return route or a battery exchange interval.

Measure power at the battery while recording instrument state and actuator commands. Then replay full sorties with missed docking, lost radio, wind shifts and service delays. The [bank supervisor](../cad/power/PS1/README.md) handles voltage recovery separately from the energy reserve.

## How does the boat recover from a voltage dip?

The [PS1 design](../cad/power/PS1/README.md) puts a small supervisor on each protected bank. Its [control contract](../models/vehicle/architecture/power-supervisor.sysml) separates supply qualification from the vessel controller’s permission to move. The [KiCad circuit](../cad/power/PS1/PS1.kicad_sch) clears drive permission in hardware. Restoring voltage leaves the latch off until the controller grants a fresh start. The proposed 20 mW standby target per island must fit inside the existing support allowance.

A motor start or a radio burst may pull a supply below the regulator’s operating range while the battery still has enough energy for the voyage. Once the load drops out, the voltage rises. Restarting on that rebound can repeat the failure. [Analog Devices explains the effect of supply resistance on lockout](https://www.analog.com/en/resources/analog-dialogue/articles/2021/02/18/14/04/adding-hysteresis-for-smooth-undervoltage-and-overvoltage-lockout.html).

I would qualify each load rail against the removable trial pack. Average pack voltage can mask a weak cell group. The [PS1 controller](../models/vehicle/architecture/power-supervisor.sysml) needs independent evidence of acceptable rail voltage and battery status.

| Event | Proposed response |
| --- | --- |
| A cell or rail reaches its falling threshold, protection trips or observations expire | Inhibit affected loads immediately. Keep independent protection active. Record the cause and block firmware activation. |
| Voltage rebounds after shedding the load | Stay inhibited. Require both cell and rail to reach their higher release limits continuously under a representative test load. A gap or dip restarts the timer. |
| The supply passes the test | Restore the controller and safety observations first. Reconcile the update journal and control ownership, then restore required services in stages. Check the rail after each step. Defer batch transfers and optional loads. |
| A stage collapses or the controller resets | Drop qualification. Retain failed starts across resets. Lock out automatic retries at the configured limit until local inspection and recommissioning. Check the independent bank separately. |

A qualified rail grants no permission to move. The controller must still evaluate return and reserve energy and require fresh authority. The [passage screen](simulation-studies.md#can-the-boat-get-to-the-reach-and-back) charges for the return before counting any on-station time.

To choose the voltage gap I need synchronized traces at the weakest cell group, pack terminals and load inputs during starts, radio bursts and drive faults. A rebound must survive the next load step. Test repeated failures under intermittent charging.

### How can one person change a pack?

The proposed modes apply to the whole vessel. A controller restart cannot cancel local service selection. [TI’s BQ76922 manual, chapter 7](https://www.ti.com/lit/ug/sluucg7/sluucg7.pdf#page=63) distinguishes chip sleep and shutdown behavior. Neither proves that a service connector is isolated from other supplies.

| Mode | Allowed activity and exit condition |
| --- | --- |
| Storage | Disconnect discretionary loads and inhibit motion. Measure standing drain and verify a local wake path. |
| Isolated exchange | Between attempts, hold local isolation and verify no energy at the accessible interface from either pack, charger, solar or service leads. The removed pack remains live internally. No hot swap. |
| Charge only | Permit protected charging within cell and temperature limits in dry conditions. Inhibit motion and exchange. |
| Powered diagnostics | Supply only the intended service circuits with limited current. Prevent backfeed and keep drives inhibited. |
| Recommissioning | Require local release. Check pack identity, polarity, retention, seals and protection. Qualify the rails in stages before a controlled actuator check. |
| Operation | Apply normal authority, reserve and fault rules. An ordinary brownout can recover autonomously within the retry budget. |

I would time the complete exchange against [SC-008](requirements.md), including isolation, seal inspection, local release and reinstatement with hand tools.

## Where does the energy decision sit?

```sysml-view SciencePowerArticle::supply direction=LR
package SciencePowerArticle {
    private import StandardViewDefinitions::*;
    view supply : InterconnectionView {
        attribute depth = 1;
        expose BlueDogScience::vessel::core;
    }
}
```

The pack and power supervisor protect the supply. The controller decides whether an extra leg still leaves enough energy for return. A working supply alone cannot settle that decision.
