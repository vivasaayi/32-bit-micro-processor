# AXA-005 — 8-channel RC servo bank PMOD module

Catalog #5 in the AruviX actuator line (`../README.md`), level **L2**.
A **74HCT541** octal buffer powered from the external servo rail fans eight
host PWM lines out to eight standard SIG/V+/GND servo headers.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Eight **independent** phase-aligned PWM channels generated in FPGA fabric —
deliberately no PCA9685; generating the channels yourself is the lesson.
The second lesson is the level shift: the 74HCT541 runs from VSERVO (5–6 V)
but its TTL-threshold inputs (VIH = 2.0 V) accept the host's 3.3 V CMOS
levels directly, so its outputs swing to full servo levels. That is the
proper 3.3 V → 5 V buffer required by the line rules — never drive 5 V
servos from the FPGA pins directly.

## Design

- SN74HCT541DW (TI), SOIC-20W, powered from **VSERVO**, not 3V3.
- **Servo power (VSERVO, 5–6 V) enters on the J3 screw terminal only — never
  through the PMOD.** The 74HCT541 absolute maximum VCC is 7 V: use 5–6 V
  servos only, never a 2S pack directly. Grounds join on the module.
- Inputs A1–A8 from PMOD pins 1,2,3,4,7,8,9,10 (all host-driven, no series
  resistors needed on the input side).
- Outputs Y1–Y8 → 100 Ω series each → servo headers J4…J11 (1x03 vertical,
  pin order **SIG / VSERVO / GND** — standard servo lead).
- ~OE1/~OE2 tied to GND through solder jumper JP1 (bridged by default =
  outputs enabled). Cut JP1 to force all outputs hi-Z; R17 (10 kΩ to VSERVO)
  then holds the enables high so the cut state is defined, not floating.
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
