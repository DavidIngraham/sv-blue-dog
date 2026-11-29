# Avionics and retained-services power references

Checked 29 November 2026. These manufacturer references motivate component
allocations and measurement questions. They are not installed Blue Dog evidence.

| Reference | Finding and permitted use |
| --- | --- |
| [u-blox MAX-M10S datasheet](https://content.u-blox.com/sites/default/files/MAX-M10S_DataSheet_UBX-20035208.pdf) | Continuous GNSS tracking is described at 25 mW. This excludes the complete antenna/board/regulator installation and is not an acquisition maximum. A 0.1 W rail allocation remains provisional. |
| [Nordic nRF9160 modem current tables](https://docs.nordicsemi.com/r/bundle/ps_nrf9160/page/_tmp/alta.nrf9160/autodita/application.current/parameters.id_current_modem.html) | Current depends on transmit power, band and TX/RX pattern. Deep sleep figures cannot justify the required 30-second reporting and event delivery. Model 2 W active/0.2 W listening with 10% active time as an explicit installation hypothesis; radio-busy sensitivity uses continuous activity. No network/range/latency claim. |
| [Raspberry Pi camera software guidance](https://www.raspberrypi.com/documentation/accessories/camera-software.html) | Its supply troubleshooting guidance allocates an added 200–250 mA for a camera. At a 5 V host supply that is roughly 1–1.25 W of added demand, not a sensor-only measurement. The documentation does not establish a four-camera, 10 Hz capture-to-track result. Host ISP/processing in an incremental measurement must not be counted again. Keep 1 W per camera as an allocation and 0.5 W only as a measurement target. |
| [Hella NaviLED Trio](https://www.hellamarine.com/shop/navigation-lights/tri-colour/naviled-trio-tri-colour-navigation-lamp/) | Manufacturer gives sailing tri-colour demand below 3.5 W, anchor below 1.5 W, and 0.4 kg including cable. This motivates a separate sailing-light line. It is not a selected lamp or a complete mode/inverted-lighting solution. The existing 0.1 kg signal mass allocation cannot accommodate this reference lamp. |
| [DFI QCS051 specification](https://www.dfi.com/Uploads/DownloadCenter/c9d08b26-c371-444c-a90f-b4a556251819/DFI-QCS051-2.5-Pico-ITX-DataSheet.pdf) | QCS6490 board reference lists 3 W typical and 7.25 W maximum without the Blue Dog workload. It supports investigating efficient compute, not claiming simultaneous four-camera acquisition, inference, tracking, logging and guidance at 3 W. The existing compute study already distinguishes board references from runtime benchmarks. |

The service model also carries 0.3 W of bus-level monitoring/housekeeping and a
5 W active/0.02 W idle sounder at 1% active time. These are unsourced design
allocations requiring hardware and duty measurements, not supplier figures.
Startup/inrush, extra camera interfaces, optical heating/cleaning and additional
mode-specific lights remain open loads. Allocated coincident demand is not an
established supply rating.

No low-power claim changes capture/discovery/ROI cadence or permits blind sectors.
The next experiment must measure the complete pipeline at those schedules, under
maximum target density and logging load, with synchronized timestamps and whole
installation power. Radio reconnection/backlog and required signaling modes must
be measured separately, then combined with chronological voyage conditions.
