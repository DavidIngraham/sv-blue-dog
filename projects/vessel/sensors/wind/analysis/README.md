# Apparent wind at the wing tip

| Mounting | Candidate | Analysis |
| --- | --- | --- |
| Upward | [W1G](../cad/up/README.md) and [ribbed shell](../cad/up/DFM/Ribs/README.md) | [Build and fit](up/README.md) |
| Downward | [W1F](../cad/down/README.md) | [Build and benchmark](down/README.md) |

The installations share the [firmware](../firmware/README.md). Compare timing, energy, exposure, reflected paths, water retention and recoverability on the same installed duty cycle. The [timing trial](../../../../../models/analyses/installed-head-trial.sysml) uses a planning allowance. It gives no credit for measured wake or idle performance.

The [layout](layout), [simultaneous circuit](concurrent_paths) and [reciprocal circuit](reciprocal) supply the pin mapping, electronics and routing functions needed to produce the boards. [Basis files](../cad/basis) are controlled generator inputs. W1G uses W1F board and clearance data. Neither installation is a manufacturing release.
