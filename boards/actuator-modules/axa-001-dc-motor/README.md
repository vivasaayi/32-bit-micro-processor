# AXA-001 — TB6612FNG dual DC motor driver PMOD module

Catalog #1 in the AruviX actuator line (`../README.md`), level **L2**.
Toshiba **TB6612FNG** dual H-bridge: two brushed DC motors, PWM + direction
per channel, standby gate.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

PWM motor drive in fabric: the PWMx + xIN1/xIN2 truth table (CW / CCW /
short-brake / stop) at up to 100 kHz, standby gating, and motor/logic power
separation. Pairs with **AXA-003** (encoder interface) for the closed-loop
PID lab — the line's signature FPGA-beats-MCU demo.

## Design

- TB6612FNG (TB6612FNG,C,8), SSOP-24. 1.2 A per bridge continuous.
- **Motor power (VM, 2.5–13.5 V) enters on the J3 screw terminal only — never
  through the PMOD.** Stay inside 2.5–13.5 V; the absolute maximum is 15 V.
  Grounds join on the module (PGND1/PGND2/GND all to the common ground).
- VCC (logic) is the PMOD 3V3. Decoupling: 2× 10 µF 25 V 0805 + 100 nF on VM,
  100 nF on VCC.
- STBY has a 10 kΩ pull-down: both bridges stay safely disabled until the
  host deliberately drives PMOD pin 9 high.
- Motor outputs: AO1/AO2 → J4, BO1/BO2 → J5 (MKDS 1x02 screw terminals).
- All PMOD lines are host-driven, so no 100 Ω series resistors (the
  sensor-line rule applies to module-driven lines only).
- Flyback: the H-bridge body diodes are the recirculation path for the motor
  windings (line flyback rule satisfied internally).
- **Line-rule exception (documented):** the TB6612FNG has no fault or
  current-sense output, so this module cannot bring a fault signal back to
  the PMOD. The high-current slot (AXA-002, DRV8871) covers current limiting.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | PWMA | AIN1 | AIN2 | PWMB | GND | 3V3 | BIN1 | BIN2 | STBY | NC | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 40 mm actuator outline), DRC, fab outputs
- [ ] `hdl/`: `pwm_gen` + motor direction controller, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
