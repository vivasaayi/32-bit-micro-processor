# AXA-005 — 8-channel RC servo bank PMOD module

Catalog #5 in the AruviX actuator line (`../README.md`), level **L2**.
A **74HCT541** octal buffer, powered from an on-board 5 V LDO, fans eight
host PWM lines out to eight standard SIG/V+/GND servo headers.

Status: **schematic generated, ERC clean (0/0), netlist reviewed, PCB laid
out, DRC clean (0 violations / 0 unconnected), fab package exported. Not
released.**

## What it teaches

Eight **independent** phase-aligned PWM channels generated in FPGA fabric —
deliberately no PCA9685; generating the channels yourself is the lesson.
The second lesson is the level shift: the 74HCT541 runs from a regulated 5 V
rail (V5BUF) but its TTL-threshold inputs (VIH = 2.0 V) accept the host's
3.3 V CMOS levels directly, so its outputs swing to full 5 V logic levels. That is the
proper 3.3 V → 5 V buffer required by the line rules — never drive 5 V
servos from the FPGA pins directly.

## Design

- SN74HCT541DW (TI), SOIC-20W, powered from **V5BUF**, not 3V3 and not
  VSERVO.
- **U2 AP2204K-5.0 LDO (SOT-23-5)** regulates VSERVO down to V5BUF (5 V) with
  C5/C6 (1 µF each, datasheet minimum). The '541's *recommended* supply is
  only 4.5–5.5 V, so wiring it straight to a 6 V servo pack was out of spec —
  a design-review finding, now fixed. Servos still get the full VSERVO rail,
  so 6 V high-torque servos remain supported. The AP2204K takes up to 24 V in,
  so it adds no new voltage ceiling of its own.
- **Servo power (VSERVO, 5–6 V) enters on the J3 screw terminal only — never
  through the PMOD.** Use 5–6 V servos only, never a 2S pack directly.
  Grounds join on the module.
- Inputs A1–A8 from PMOD pins 1,2,3,4,7,8,9,10 (all host-driven, no series
  resistors needed on the input side).
- Outputs Y1–Y8 → 100 Ω series each → servo headers J4…J11 (1x03 vertical,
  pin order **SIG / VSERVO / GND** — standard servo lead).
- ~OE1/~OE2 tied to GND through solder jumper JP1 (bridged by default =
  outputs enabled). Cut JP1 to force all outputs hi-Z; R17 (10 kΩ to **V5BUF**)
  then holds the enables high so the cut state is defined, not floating.
  R17 pulls to V5BUF rather than VSERVO so the enable input can never exceed
  the '541's input abs-max of VCC + 0.5 V.
- Decoupling: 100 nF at the '541 plus 3× 10 µF 25 V 0805 bulk on VSERVO
  (GRM21BR61E106KA73L — 25 V rating keeps derated capacitance healthy at 6 V;
  eight stalling servos brown out thin rails, bulk quality matters).
- Per-channel current limiting vs. a bulk polyfuse on VSERVO is a deferred
  line decision (`../README.md` open decisions); neither is fitted yet.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | PWM1 | PWM2 | PWM3 | PWM4 | GND | 3V3 | PWM5 | PWM6 | PWM7 | PWM8 | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 40 mm actuator outline), DRC, fab outputs
- [ ] `hdl/`: `pwm_gen` (8-channel, phase-aligned 50 Hz), testbench, demo
- [ ] Polyfuse / current-limit decision for the servo rail
- [ ] BOM export and availability check, design-review checklist
