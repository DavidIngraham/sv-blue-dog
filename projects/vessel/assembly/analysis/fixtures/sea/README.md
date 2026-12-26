# Matched immersion and W1G inputs

The [current editable vessel](../../../candidates/reference/cad/README.md) has one assembly.
These numerical inputs preserve the loading and measured triangle order for
the [Gorge studies](../../../../../../docs/simulation-studies.md) and [storm trial](../../../../../../studies/sailing/storm.md).
They are in hundredths of a millimetre in the construction frame. The
1,200 mm reference supplies the common surfaces for the airflow and
hydrostatic tables. The two other cases store only changed motion groups
and the shoulder study. Each reconstructed mesh must reproduce its original
SHA-256 before use. The original STEP digests identify the numerical study.

Changes in installed mass, steering, head or hull hardware require their
own trim, immersion and airflow studies. Keep the fixed-loading comparison
independent. The [comparison exporter](../../prototype.py) writes trial
geometry under `build/analysis`. Its `pack_controls` function deliberately
replaces these inputs only when re-establishing that entire experiment.
