# AXA-002 — DRV8871 high-current DC motor driver PMOD module

Catalog #2 in the AruviX actuator line (`../README.md`), level **L2**.
TI **DRV8871** single H-bridge: 3.6 A peak, 6.5–45 V, resistor-programmed
current limit — the feature the TB6612 slot (AXA-001) lacks.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

High-current PWM drive with hardware current regulation: the IN1/IN2 truth
table (forward / reverse / brake / coast), and why a stalled motor does not
smoke the driver — when winding current reaches I_TRIP the bridge chops
automatically. Compare stall behaviour against AXA-001 to see the lesson.

## Design

- DRV8871DDA (TI), HTSOP-8 with PowerPAD.
- **Motor power (VM, 6.5–45 V) enters on the J2 screw terminal only — never
  through the PMOD.** Grounds join on the module.
- **6.5 V minimum:** the DRV8871 UVLO sits at ~6.5 V, so this module will
  not run from a 5 V USB brick. Use 2S/3S LiPo, 12 V, or 24 V supplies.
- Current limit: DRV8871 datasheet formula **I_TRIP (A) = 64 V / R_ILIM (kΩ)**.
  Fitted R1 = 30.9 kΩ (E96, RC0603FR-0730K9L) → **I_TRIP = 64 / 30.9 = 2.07 A**.
  Swap R1 to move the limit (e.g. 21.0 k → 3.0 A, 64 k → 1.0 A).
- Bulk: 2× 10 µF 50 V X7R 1210 (GRM31CR71H106KA12L) + 100 nF 50 V 0603
  (GRM188R71H104KA93D) on VM — all rated for the full 45 V rail.
- Motor output OUT1/OUT2 → J3 (MKDS 1x02 screw terminal).
- Both PMOD lines are host-driven, so no 100 Ω series resistors (the line
  rule applies to module-driven lines only).
- Flyback: internal H-bridge body diodes (line flyback rule satisfied
  internally).
- **Line-rule exception (documented, same as AXA-001):** the DRV8871 has no
  fault output pin, so no fault signal returns to the PMOD. Current limiting
  is internal and autonomous.

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | IN1 | IN2 | NC | NC | GND | 3V3 | NC | NC | NC | NC | GND | 3V3 |

IN1/IN2: `10` forward, `01` reverse, `11` brake (low-side slow decay),
`00` coast (device sleeps after 1 ms).

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (20 × 40 mm actuator outline, PowerPAD thermal vias), DRC, fab outputs
- [ ] `hdl/`: `pwm_gen` + direction controller reuse from AXA-001, testbench, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
