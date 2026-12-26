# Project map

| Product | Responsibility | Entry points |
| --- | --- | --- |
| [Science vessel](vessel/README.md) | Complete articles, physical subsystems, electronics and embedded targets | [Candidates](vessel/assembly/candidates), [integrated analysis](vessel/assembly/analysis/README.md), [VC1 firmware](vessel/avionics/controller/firmware/README.md) |
| [Simulation](simulation/README.md) | Host and WebAssembly plant, observations, scenarios and visualization | [River](simulation/src/river), [replay](simulation/replay), [shared control](../libraries/autonomy/README.md) |
| [Shore system](shore/README.md) | Local station, network gateway, backend, operator and public views | [Station](shore/station), [gateway](shore/gateway), [backend](shore/backend), [web](shore/web), [deployment](shore/deploy), [API](shore/API.md) |
| [Ethernet AIS](ethernet_ais/README.md) | Independent receiver application with its own installation assumptions | [Engineering analysis](ethernet_ais/analysis), [E1 and E2](ethernet_ais/cad/README.md) |
| Test equipment | Workshop fixtures outside the vessel mass and power budget | Flow stand [CAD](test_equipment/flow_stand/cad/README.md), [analysis](test_equipment/flow_stand/analysis) and [firmware](test_equipment/flow_stand/firmware/README.md), [SWD jig](test_equipment/swd_jig/cad/SWD.md) |

Use `analysis/` for the component's reusable engineering calculations, `cad/` for native mechanical or electrical design and manufacturing inputs, `firmware/` for the embedded target and `tests/` for component checks. Create only the directories a project needs. The [study index](../studies/README.md) connects experiments across products.
