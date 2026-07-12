# Prototype-0 minimum-boot routing trial: phase 1

Status: generated clock/LED routing trial; not fabrication approved.

- Trace geometry: 0.20 mm
- Via geometry: 0.45/0.25 mm
- Unfilled-zone ratsnest: 535 -> 531
- Ratsnest edges closed: 4
- CLK_25MHZ_RAW: Y3 to R62 PASS
- CLK_25MHZ: R62 to U1 PASS
- LED0: U1 to R73 PASS
- LED0_A: R73 to D15 PASS

## Blocking review

- Clock return-path and edge-rate review remain required.
- Flash, recovery JTAG, PROGRAMN, INITN, and DONE remain open.
- Canonical promotion and KiCad DRC remain release gates.
