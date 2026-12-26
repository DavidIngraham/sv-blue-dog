# Shared libraries

| Library | Used for |
| --- | --- |
| [sysml-python](sysml-python) | Native numerical export, compilation and runtime adapters |
| [OpenSysML Python extensions](opensysml-python-extensions) | Python integrations with the pinned OpenSysML client |
| [Failure analysis](failure-analysis) | Versioned SysML sources and checksums |
| [Autonomy](autonomy/README.md) | Platform-neutral sailing control and estimation |
| [Boot](boot/README.md) | Common boot selection, update service, transport and host checks |
| [KiCad](kicad/README.md) | Shared PCB artwork, footprints and programming contacts |

Reusable model definitions stay in [models/libraries](../models/libraries).
Board-specific symbols, local footprints and fabrication releases live with
their [projects](../projects/README.md). Install the Python libraries using
the [repository setup](../README.md#work-locally).
