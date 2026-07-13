# AXL-009 — GPIO expander lab PMOD module (MCP23017)

Catalog #9 in the AruviX lab line (`../README.md`), level **L3**. The I2C
register-map lesson with instantly visible results — and pin multiplication
for big projects (16 IO for 2 PMOD data pins).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The canonical register-map pattern: **IODIR** (direction), **GPPU**
(internal ~100 kΩ pull-ups), **GPIO** (read), **OLAT** (write) — twice, once
per port. Write `IODIRA=0x00`, walk `OLATA`, watch the LED bar; write
`GPPUB=0xFF`, read `GPIOB`, see buttons active-low with **no external
resistors** (the internal-pull-up lesson). Then IOCON/INTCON/GPINTEN for
interrupt-on-change out of INTA/INTB.

## Design

- **MCP23017-E/SS** (`Interface_Expansion:MCP23017x-x-SS`, SSOP-28 stock
  footprint).
- GPA0–7 → 330 Ω → green LED (0603, APT1608SGC) → GND: ~5 mA each.
- GPB0–7 → tactile button (Alps **SKQGABE010**, proven MPN) directly to
  GND; the chip's internal pull-ups replace external resistors
  (enable `GPPUB` — documented on the schematic).
- INTA → PMOD 1, INTB → PMOD 2, each with 10 kΩ pull-up + 100 Ω series:
  configure IOCON for open-drain (or active-low push-pull); the pull-up
  satisfies the line's open-drain rule either way.
- I2C on PMOD 3/4 (repeat 9/10), standard 4.7 kΩ pull-ups behind JP1/JP2.
- Address: A0 on solder jumper JP3 (GND/VDD → **0x20**/0x21 default 0x20),
  A1/A2 tied to GND.
- ~RESET: 10 kΩ pull-up only (no host reset line).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | INTA | INTB | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (LED bar and button row on the outline edges), DRC, fab
- [ ] `hdl/`: I2C master + register-map lab, testbench
- [ ] BOM export and availability check, design-review checklist
