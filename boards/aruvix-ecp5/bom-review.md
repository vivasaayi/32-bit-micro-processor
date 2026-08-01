# BOM and prototype procurement review

Status: **major components identified; not yet purchase-release ready**.

The root schematic exports a grouped BOM with 67 line items including DNP
options. Regenerate it from this directory with:

```sh
kicad-cli sch export bom aruvix-ecp5.kicad_sch -o manufacturing/aruvix-ecp5-bom.csv \
  --fields 'Reference,Value,Footprint,Manufacturer,MPN,Description,Datasheet,QUANTITY,DNP' \
  --labels 'Refs,Value,Footprint,Manufacturer,MPN,Description,Datasheet,Qty,DNP' \
  --group-by 'Value,Footprint,Manufacturer,MPN,DNP' \
  --sort-field Reference
```

Use `--exclude-dnp` only when producing the population BOM after the unused
DCU policy is decided. The default export deliberately includes those choices.

## Identified long-lead and risk parts

| Item | Frozen MPN | Quantity per board | Procurement note |
| --- | --- | ---: | --- |
| FPGA | `LFE5UM5G-85F-8BG554I` | 1 | Buy sufficient prototype and rework inventory from an authorized source; inspect date code, moisture sensitivity, and tray/reel handling requirements. |
| FTDI bridge | `FT2232HL-REEL` | 1 | Confirm authorized distribution and EEPROM programming flow before the first assembly run. |
| SPI flash | `W25Q128JVSIQ` | 1 | Confirm package marking and 3.3 V grade. |
| SFP+ connector | `UE76A205000T` | 1 | Mechanical footprint remains provisional. |
| SFP+ cage | `U77A1618200T` | 1 | Verify cage/connector fit and board-edge keep-out together. |
| USB-C receptacle | `USB4105-GF-A` | 1 | Shared USB 2.0 debug and PD-power port; verify its exact GCT footprint, shell tabs, and edge keep-out. |
| USB-C PD controller | `TPS25751ADREFR` | 1 | SafeMode sink-only configuration; select the exact configuration EEPROM and program the generated 5 V / 3 A-only image before purchase release. |
| USB-C PD EEPROM | `24LC512-I/SN` | 1 | 64-Kbyte I2C EEPROM at `0x50`; program and read back the generated TPS25751A image. |
| PD EEPROM header | `1x3, 2.54 mm` | 1 | J9 exposes SCL/SDA/GND for initial U10 programming; choose the production connector or mark it DNP after bring-up. |
| USB-C VBUS clamp | `TVS2200DRVR` | 1 | Verify the WSON footprint and place directly behind J3 on raw VBUS. |
| Raw-VBUS bypass | C135, 4.7 uF 25 V X7R | 1 | Coordinate the final MPN and voltage rating with the TVS2200 maximum clamp and the declared surge test; C140/C141 are downstream of the protected PPHV path. |
| HDMI | `10029449-111RLF` | 1 | Verify connector drawing against the selected KiCad footprint. |
| microSD | `104031-0811` | 1 | Verify insertion direction, overhang, and detect-switch pad mapping. |
| 125 MHz LVDS XO | `SIT9121AI-2B3-25S125.000000` | 1 | Validate oscillator lead time and the actual DCU loopback plan. |

## Still required before a purchase order

1. Give every generic resistor, capacitor, header, test point, and 22 nF HDMI
   capacitor an approved manufacturer MPN and package rating. The current BOM
   intentionally leaves several such parts generic.
2. Freeze Y2's 27 pF load-capacitor selection after crystal load-capacitance
   and layout-parasitic review.
3. Confirm the FPGA, SFP+ connector/cage, all board-edge connectors, and every
   protection device footprint against current manufacturer drawings.
4. Generate and read back the `TPS25751ADREFR` 5 V / 3 A-only full-flash
   image, then review the SafeMode sink path and all reference passives before
   releasing the USB-C power BOM.
5. Resolve the unused-DCU DNP population with Lattice support before ordering
   an assembly BOM.
6. Review the shared JTAG bus before bring-up: when driving recovery header J2,
   keep the FT2232H unpowered or in reset to prevent driver contention through
   R50-R53. See `debug-bridge-plan.md`.
7. Compare each MPN against the selected assembler's catalog and decide which
   parts are consigned, substituted under an approved alternates list, or hand
   installed.
8. Buy enough components for assembly yield, bring-up loss, and at least one
   rework attempt; the FPGA and board-edge connectors should not be single-unit
   purchases.

## Prototype bring-up spares

Set aside spare flash, FT2232H, USB-C/HDMI/microSD connectors, SFP+ cages,
oscillators, regulators, fuses, ferrites, and at least one extra FPGA per
prototype batch. Keep one unassembled board for signal-integrity and recovery
experiments rather than consuming every board in functional bring-up.
