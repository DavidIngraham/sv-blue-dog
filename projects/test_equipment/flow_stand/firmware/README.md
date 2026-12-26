# ESP32 controller for the temporary flow stand

[Mechanical build](../cad/README.md) · [Workshop PDF](../cad/Workshop.pdf) · [Panel preview](panel.html) · [W1F protocol](../../../vessel/sensors/wind/firmware/README.md)

Use the **bench** environment first. The offline HTML preview illustrates the controls. The actual ESP32 serves the same page with live requests. The controller runs one station at a time. It never turns the disc. There is no S1 traffic, Bluetooth acquisition, automatic airflow regulation, RPM telemetry or power measurement. Calypso readings are entered from its app. The controller can log W1F data automatically.

## Electrical setup

The compile target is a classic dual-core ESP32 DevKit / WROOM with 4 MB flash, Arduino ESP32 2.x under PlatformIO espressif32 6.10.0. Verify markings before use. PSRAM modules can reserve 16/17. C3, S2, S3 and single-core devices require a separate board and pin review, including core affinity, UART and RMT availability. Set all four PIN_ definitions together if overriding defaults in src/main.cpp.

| Signal | Connection |
| --- | --- |
| ESP32 USB | Power and serial console at 115200. Keep USB available to read the new password on every reset. |
| GPIO18 | One ESC signal lead, common signal ground. Optional 220 Ω series resistor and 10 kΩ pulldown at signal input if available. Verify 3.3 V compatibility. |
| GPIO27 | Normally-open enable switch to ground, internal pull-up. Place by the operator. Open inhibits drive. This is independent of the web UI but still firmware-mediated. |
| GPIO16 RX2 | W1F J1 pin 3, board TX, 3.3 V logic |
| GPIO17 TX2 | W1F J1 pin 4, board RX, 3.3 V logic |
| W1F J1 pins 1 and 2 | Independent regulated 5 V and ground. Use a common signal ground. Keep motor current out of this branch. |
| ESC power | Separate matched source, fuse at source, load-rated physical cutoff and ESC. Connect three phases to motor. No red BEC power wire to ESP32. |

Wire with supplies isolated. Keep short signal and return pairs clear of the motor leads. Avoid driving an unpowered W1F. Use the Calypso alone first if the sensor board is absent. No power, motor or ESC rating follows from the prop size. Keep the power disconnect reachable from behind the shield. A jumper on 27 is useful for prop-free commissioning. If it would require approaching a powered rig to reset, run a wired switch to the operator instead.

## Build and connect

From the repository root with PlatformIO Core 6.1.18, replace COM5 with the actual port. Upload only to the identified board. Upload replaces existing contents at the application and boot offsets. Preserve any project you need first.

~~~sh
pio run -d projects/test_equipment/flow_stand/firmware -e bench
pio run -d projects/test_equipment/flow_stand/firmware -e bench -t upload --upload-port COM5
pio device monitor -p COM5 -b 115200
~~~

Open the serial monitor, reset the board and copy the random password. Join **W1F-Stand** on one phone or laptop and open [the local panel](http://192.168.4.1/). Stay connected without Internet. Keep the panel foregrounded. Record the Calypso on another device if foregrounding its app would hide the controller. Files are kept in RAM. Export before power loss, flashing or reopening a serial monitor that resets the board.

Bench mode bypasses the enable switch and leaves the ESC output unconfigured. **Disconnect the ESC in bench mode.** It still talks to a connected W1F. You can use a separate guarded fan in this mode. The displayed command is then only a run label. For the active build repeat the commands above with environment **dshot**, initially with no prop installed. Never swap the environments while the ESC is connected to motor power.

For the [basic box](../cad/README.md#first-session), stay in bench mode with the ESC disconnected. Choose W1F, enter the current angle and log a 30 s station with the flaps closed. Repeat with both ends open and a gentle external breeze. Stop the fan before moving the head. Save the CSV. The bolted wheel and the motor checks below apply when adding the 6030.

## Prove the stop path first

1. **No propeller.** With the drive supply disconnected, check the ESC, controller, motor, wire routing, hub and permitted voltage/current combination. Set the ESC to normal one-way DShot300, no reversible or bidirectional mode, no hold-last throttle. Verify signal-loss behavior against its documentation. Use only an ESC that stops on loss of signal. A dedicated high-priority task sends individual frames and can cease transmitting if the controller fails.
2. Boot with GPIO27 open. Verify the label says LIVE. If available, use a scope to check idle command zero and 16 bits per packet. The [RMT transmitter](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32/api-reference/peripherals/rmt.html) uses a 40 MHz tick, 133 ticks per bit with 50 or 100 high. [DShot](https://betaflight.com/docs/development/API/Dshot) values 1–47 are blocked. The live build permits 48–240 in raw units. That cap is an experimental bound. It guarantees neither startup nor safe thrust, speed or current.
3. With physical restraint and independent cutoff, supply ESC power and let it initialize at zero. Close the enable, confirm the area, arm and wait two seconds. Start a short Calypso-mode run. Do not raise the ceiling to cure failure to start. Stop if the motor stutters. Verify the web stop, open-enable stop, hidden-tab or link-loss stop, maximum run time, controller reset, signal removal and physical cutoff separately. Confirm no restart after reconnection. Return enable to open between tests.
4. Arm expires in 15 s. Each start ramps from 48 over 2 s, settles for 4 s, then records for 3–90 s. The output task requests zero on loss of its owner's heartbeat for 1.2 s, enable opening, a detected late drive iteration, or elapsed time. A hidden page requests stop. A web command cannot guarantee immediate stop. Use the electrical cutoff on any unexpected behavior.
5. Observe direction without prop. Isolate all power before fitting the matched 6030. Complete the guard, restraint and independent shielding checks in the [assembly notes](../cad/README.md). Keep every run attended. Recheck with the shortest runs first. Stop the motor, open enable, isolate motor power and verify zero motion before reindexing or approaching the fixture.

## Guided measurement

- **Map the empty test plane.** A 200 mm square lane needs 0.080 m³/s (170 CFM) at 2 m/s and 0.200 m³/s (424 CFM) at 5 m/s. The 174 mm aperture has about 0.016 m² clear grille area before accounting for the motor and supports. At 2 m/s in the lane, the mean velocity through those openings would already be about 5 m/s. A 6030 may fall short. Begin without screens. Map the centre and offsets of ±40 mm horizontally and vertically using the Calypso on a movable temporary support or a small probe. Log centre readings before and after each test. Add straightening only if the measured improvement warrants the loss of flow. Do not remove safety guards to gain speed.
- **Reference run.** Select Calypso. Set its index mark upstream for 0°. Pick a verified stable command, 30 s initially. Check the dial and locks. Record the app readings during Record only. After stop enter the station's mean speed and wind-from angle, using a circular mean around north. Save before the next run. Use the same settings for W1F, then repeat Calypso. The reference cannot establish free-stream truth or high-frequency turbulence.
- **W1F preparation.** Follow the [head bench procedure](../../../vessel/sensors/wind/firmware/README.md) for electrical checks, channel order, mirror step and swap before using wind output. With fan supply isolated, enable open, W1F awake in command mode and the normal receiver assignment, select W1F calibration. Take Blank with no mirror. Install at 29 mm and take Still using an independent estimate of sound speed. Repeat after any head reset or failed calibration. The panel cannot detect a reset between commands. Never zero in residual airflow.
- **Sweep.** Align positive AC flow axis with the disc notch. At 0° the notch points upstream. Rotate clockwise viewed from above for positive yaw. Begin at −150°, progress by 30° to +180°, then reverse to unwind. Physically lock both screws and confirm the next angle in the panel at each stop. No automatic restart. Start with a single heading and compare both channels before doing a full sweep. Twelve 30 s stations consume 360 rows. A three-head-sequence comparison at all headings uses 1,080 rows. Download between sweeps.
- **Separate energy check.** The web controller polls W1F with individual wind commands at about 1 Hz. It does not exercise the Stop 1 stream. For power, disconnect the ESP32 UART and use the W1F stream reader and a separate whole-head current measurement.

## Data interpretation

Export CSV while idle. Storage allows 80 runs and 1,200 rows until reset. Each row contains the build mode, run number, head, entered yaw modulo 360, requested DShot command, planned seconds, completion reason, ESP32 uptime at the request, status and W1F telemetry when available. The Calypso mean repeats on that run's timer rows. Count it once per run. The station yaw is a manual label. Compare plan length with actual rows, retaining interrupted runs and all failures.

| Status | Meaning |
|---|---|
| 0 | CRC-valid W1F vector with the expected echo and bounds |
| Positive | W1F fault or diagnostic bits |
| −1 / −2 | No response within 500 ms / partial, corrupt or late packet |
| −3 | Calypso timer row, no live reference telemetry |
| −4 / −5 | Unexpected sequence / stopped before first sample |

Use only valid vectors for error calculations and report rejection separately. With the defined orientation, speed is hypot(x,y) and tunnel wind-from direction is yaw + atan2(−y,−x) in degrees, wrapped to ±180°. Check the sign using a known 90° turn. Do not assign a direction to calm air. Compare repeated runs at matched airflow, temperature and supply voltage. This fixture does not qualify installed wind accuracy.

For the [inverted W1F mount](../cad/Roof.pdf), label the log ROOF when saving. Keep the notch aligned to positive AC and yaw clockwise as viewed from above. The controller still exports raw head axes. Negate Y once in the upright formula, giving yaw + atan2(+y,−x). Verify the sign at a known +90° turn. Recheck the reflector gap and recalibrate after changing orientation.

For the [inverted Portable Mini](../cad/README.md#swap-the-mini-and-w1f), select Calypso, enter raw relative apparent wind and record the orientation. Check the app at 0° and clockwise +90° viewed from above. Subtract an uncorrected inverted angle from yaw. Add the reported angle instead if the app already corrects for inversion. Wrap results to ±180°.

## Local verification

Native tests exercise command bounds, timeouts, wraparound and packet corruption. The browser test uses scripted HTTP replies in headless Chrome. Neither operates hardware.

~~~sh
g++ -std=c++17 -O2 projects/test_equipment/flow_stand/firmware/test_control.cpp -o build/analysis/flowstand/test.exe
build/analysis/flowstand/test.exe
uv run --no-project --with playwright==1.55.0 python projects/test_equipment/flow_stand/firmware/check_panel.py
pio run -d projects/test_equipment/flow_stand/firmware -e bench -e dshot
~~~
