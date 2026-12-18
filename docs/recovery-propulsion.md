# What would I spend motor power on?

[Series guide](index.md) · Previous · [Is a wing worth carrying?](sail-trade.md)

## When does propulsion help the measurement?

Imagine launching five kilometres downstream of the survey line. With six hours to get there, arriving two hours earlier has little value if the reference measurement still happens at the same time. On another day, those two hours could save the only paired observation I get.

The [passage comparison](simulation-studies.md#can-the-boat-get-to-the-reach-and-back) puts numbers on that choice. At the trial current of 0.4 m/s, sailing gets me there in 4.63 hours. Assistance gets me there in 2.31 hours. Both reach the appointment. Running the motor on both legs costs about 126 Wh more in transit. That’s more than two days of the [sailing load](energy.md).

I would try a closer launch first. If access is limited, the next experiment is to use the motor only where measured progress drops below what I need to reach the station or return. The existing calculation assumes continuous assistance on both legs. The energy saved by shorter bursts still needs testing.

## What if something breaks?

The sealed core has an interface for one optional electronic speed controller (ESC). A separate protected supply branch and local cutoff let me inhibit the drive. Steering, the main battery and the vessel controller are still shared.

| Situation | What I can reasonably ask of the drive |
| --- | --- |
| Wind dies with steering and power available | Check return energy before committing to another pass. |
| Propeller stirs sediment or bubbles reach the inlet | Flag the affected reading and measure how long the water takes to clear. |
| Steering fails, the boat inverts or power is lost | Use the independent retrieval plan. I can’t assume the motor will get the boat home. |

I need measured thrust, current and steering response with the actual keel and lab installed. The same test should tell me whether I can run the instrument while motoring or need a quiet interval before sampling.

---

Continue with [Power between visits](energy.md).
