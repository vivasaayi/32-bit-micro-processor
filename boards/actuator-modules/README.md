# AruviX actuator module product line

A companion line to `../sensor-modules/`: small actuator and robot-integration
PCBs that plug into the AruviX ECP5 board (or any PMOD host) and turn the
platform into a mechatronics curriculum. The sensor line teaches *reading* the
world; this line teaches *moving* it — PWM generation, closed-loop control,
motion profiles, and field-oriented control in FPGA fabric.

Status: **schematic capture complete — all 12 modules ERC 0/0 (--severity-all),
netlist-membership verified, deterministic generators.** Companion power
boards and the robot backplane remain separately scoped. Directory naming: `axa-<catalog##>-<function>`
(AXA = AruviX Actuator). All part picks below are verified present in the
stock KiCad 9 symbol libraries per the platform stock-assets-only rule;
exceptions are listed in the deferred section.

## The one rule that differs from the sensor line

**Motor power never flows through the PMOD connector.** Every module that
drives a load has a separate power input (screw terminal or XT30, DNP-able
per the assembly standard) and the PMOD carries 3.3 V logic only. Grounds
join at the module. This separation is itself part of the curriculum:
kickback, decoupling, star grounding, and why logic and motor rails are kept
apart.

Additional line-specific rules:

- Every driven output gets flyback/clamp protection appropriate to the load.
- Every driver module brings fault/current-sense signals back to a PMOD pin —
  closed-loop and fault-aware design is the point, mirroring the sensor
  line's interrupt-pin rule.
- Logic outputs that must reach 5 V peripherals (servos, WS2812) go through a
  proper 3.3 V→5 V buffer (74AHCT125/74HCT541), never direct.
- Shared outline family and PMOD plug template from
  `../sensor-modules/common/`; 20 × 40 mm default (power connectors need the
  room), 2-layer, 0603 passives.
- **HDL deliverable is mandatory**, same as the sensor line: reusable Verilog
  controller, self-checking testbench, demo on the open-source ECP5 flow.

## Catalog — 12 modules in 4 categories

### 1. Drive — DC motors (L2–L4)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 1 | Dual DC motor driver | TB6612FNG | PWM + dir ×2, STBY | L2 |
| 2 | High-current DC driver | DRV8871 (3.6 A, current limit) | PWM ×2 | L2 |
| 3 | Motor encoder interface | 74HC14 Schmitt, 2× quadrature + hall inputs | GPIO | L2 |
| 4 | Discrete H-bridge lab | 4× logic-level FETs (AO3400/AO3401 class) | 4× gate PWM | L4 |

Module #3 pairs with N20/JGA25-class gearmotors with encoders; #1 + #3
together are the closed-loop PID lab — hardware quadrature decode at MHz
rates is the signature FPGA-beats-MCU demo. Module #4 teaches dead-time
insertion and shoot-through the honest way: the FPGA generates all four gate
signals and the testbench must prove no overlap.

### 2. Drive — steppers, servos, BLDC (L2–L5)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 5 | RC servo bank | 8 channels, 74HCT541 buffer, 5–6 V servo rail input | 8× PWM | L2 |
| 6 | Stepper driver | TMC2209 (soldered, not socketed) | step/dir + UART + diag | L3 |
| 7 | BLDC/FOC driver | STSPIN230 + shunt sense | 3-phase PWM + sense | L5 |

No PCA9685 on the servo bank — generating eight independent PWM channels in
fabric *is* the lesson. The TMC2209 UART adds a serial-config lesson on top of
step/dir motion profiles (acceleration ramps in hardware). #7 is the line's
flagship: sensorless/hall FOC implemented in fabric, the actuator-side
counterpart of the OV7670 camera module.

### 3. Switching and lighting (L1–L2)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 8 | Low-side driver pack | ULN2003A, 4 channels + flyback, screw terminals | GPIO | L1 |
| 9 | WS2812 LED driver | 74AHCT125 level shift, strip connector + local 5 V | single-wire 800 kHz | L2 |

#8 drives solenoids, relays, pumps, and vibration motors — the cheapest
useful module in the line. #9 finally puts the WS2812 timing lesson (already
name-checked in the sensor-line learning path) into the catalog.

### 4. Robot integration (L3–L4)
| # | Module | Part | Interface | Level |
| --- | --- | --- | --- | --- |
| 10 | CAN bus node | MCP2542 (3.3 V logic transceiver) | TXD/RXD | L4 |
| 11 | RS-485 node | SN65HVD-class 3.3 V transceiver | UART + DE/RE | L3 |
| 12 | E-stop / power gate | high-side FET switch, latching stop input, status out | GPIO | L2 |

#10 deliberately ships only a transceiver, no MCP2515: implementing the CAN
controller (bit stuffing, CRC, arbitration) in fabric is an L4 showpiece.
#11 is the pragmatic multi-drop bus for robots that just need to work.

## Companion power boards (not PMOD modules)

Robot power lives in the main `boards/` line next to the USB-C family, since
these are host-power infrastructure, not PMOD peripherals:

| Board | Purpose | Status |
| --- | --- | --- |
| `../battery-power-input/` | 2S/3S LiPo in (screw terminal; XT60 open), AP63205/AP63203 bucks, DMP4015 reverse protection, INA226 telemetry, jumpered 2S/3S UVLO | Schematic ERC-clean, netlist verified |
| `../robot-power-dist/` | Master-gated (e-stop loop + EN) fused 4-channel fan-out, INA226 per channel (0x40/41/44/45), wire-OR alert | Schematic ERC-clean, netlist verified |

Design note: the original plan named BQ297xx protection — that family is
single-cell; multi-cell hobby packs keep their balance-charger workflow and
the boards do input protection + telemetry instead (see each README's
safety-boundary section).

## Capstone: robot carrier backplane

The board that turns the module collection into an actual robot: ECP5 PMOD
sockets broken out, battery input, mounting/wiring for two drive modules and
the encoder interface, sensor sockets facing outward. Scoped after Phase A
proves the drive modules; it is the mechatronics counterpart of a chassis
motherboard and the product story for the whole line.

## Rollout phases

- **Phase A — core drive:** #1, #3, #5, #6, plus #8 as panel filler. Gets a
  differential-drive rolling robot (motors + encoders + a servo pan head)
  working end to end. Panelize together like sensor Phase 1.
- **Phase B — robot power:** `battery-power-input/` and `robot-power-dist/`;
  reuse the USB-C multi-rail board's regulator experience.
- **Phase C — flagships and glue:** #4, #7, #9, #10, #11, #12, then the
  carrier backplane.

## HDL library additions (extends `sensor-modules` Phase 0 cores)

`pwm_gen` (N-channel, phase-aligned), `quad_decoder` (4×-count with glitch
filter), `pid_core` (fixed-point, testbench against a golden model),
`step_profile` (trapezoid/S-curve step generator), `deadtime_gen`,
`ws2812_tx`, `can_ctrl` (Phase C). Each with self-checking testbenches, same
release bar as the sensor line.

## Deferred / substitution notes

| Item | Blocker | Path |
| --- | --- | --- |
| DRV8874/8876 (current-regulated single driver) | No stock KiCad assets | DRV8871 covers the slot; revisit if the library gains them |
| A4988/DRV8825 socketed carrier | Socket is trivial (generic headers) but TMC2209 has a native stock symbol and is the better teaching part | Soldered TMC2209 chosen instead (#6) |
| Gate-driver-based high-power BLDC (DRV83xx) | No stock assets for DRV8300–8323 | STSPIN230 (stock) covers low-voltage FOC; high-power ESC is a future line |
| AS5600 magnetic encoder for motor shafts | No stock assets (same as sensor line #20) | TLV493D substitution already made in sensor line; reuse for rotor angle |

## Open decisions

- XT30 vs. screw terminals as the default motor-power connector (XT30 has no
  stock footprint; screw terminals do — likely start there, XT30 later).
- Whether the servo bank needs per-channel current limiting or just a bulk
  polyfuse on the servo rail.
- Whether #12 (e-stop) should be folded into `robot-power-dist/` instead of
  being a standalone module.
