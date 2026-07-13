# AXO-006 — SSD1306 OLED carrier PMOD module

Catalog #6 in the AruviX output line (`../README.md`), level **L3** (I2C).
Socketed carrier for the ubiquitous 0.96" **SSD1306** 128×64 I2C breakout —
the bare OLED flex has no stock KiCad assets and the breakout is what every
student already owns (same carrier pattern as sensor modules axs-021/axs-046).

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

The first graphic framebuffer: 1 KiB of display RAM the host owns. HDL
ladder: I2C init-sequence ROM player → pixel writes → full framebuffer with
font ROM (`chargen`). I2C address **0x3C** on virtually all 0.96" breakouts
(a 0x3D strap variant exists — scan the bus first).

## Design

- J2 = 1×4 pin socket (`Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_
  Vertical`), wired **1 GND, 2 VCC(3V3), 3 SCL, 4 SDA**.
- **PIN-ORDER WARNING (also printed on the schematic, must go on silk):**
  the market splits between GND-first and VCC-first breakouts, and reversed
  power kills the module instantly. Compare your breakout's silkscreen with
  the carrier silkscreen before plugging; if it differs, don't force it.
- Runs from PMOD 3V3 (breakout's onboard charge pump makes the panel
  voltage; 20–30 mA typical draw is PMOD-safe).
- Standard I2C module pattern: 4.7 kΩ pull-ups through cuttable JP1 (SDA) /
  JP2 (SCL) jumpers — most breakouts carry their own 10 k pull-ups, the
  parallel combination is still legal, and the jumpers let you shed ours
  when chaining.
- 100 nF + 10 µF at the socket (charge-pump switching current).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | NC | NC | SCL | SDA | GND | 3V3 | NC | NC | SCL | SDA | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout (socket orientation silk both ways), DRC, fab outputs
- [ ] `hdl/`: I2C master reuse + SSD1306 init/framebuffer core, ECP5 demo
- [ ] BOM export and availability check, design-review checklist
