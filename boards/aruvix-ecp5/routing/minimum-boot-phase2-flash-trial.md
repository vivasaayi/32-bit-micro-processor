# Prototype-0 minimum-boot routing trial: phase 2 flash

Status: generated Master-SPI flash routing trial; not fabrication approved.

- Trace geometry: 0.20 mm
- Via geometry: 0.45/0.25 mm
- Flash, MCLK, and transition vias: 10
- Unfilled-zone ratsnest: 531 -> 518
- Ratsnest edges closed: 13
- FPGA-to-flash data, chip-select, and clock paths: PASS
- Required SPI signal pulls: PASS
- In4.Cu carries CS and MCLK; In1.Cu remains the solid primary ground plane.

## Blocking review

- SPI edge-rate, return-path, and flash-vendor timing review remain required.
- The provisional In4.Cu ground-pour incisions require return-path review.
- Recovery JTAG, PROGRAMN, INITN, DONE, and mode straps remain open.
- Canonical promotion and KiCad DRC remain release gates.
