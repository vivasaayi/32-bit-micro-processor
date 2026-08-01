# Prototype-0 minimum-boot routing trial: phase 3 configuration

Status: generated configuration/control routing trial; not fabrication approved.

- Trace geometry: 0.20 mm
- Via geometry: 0.45/0.25 mm
- New target-transition/stitching vias: 8
- PROGRAM switch moved to: 152.0, 139.0 mm
- Routed signal layers: B.Cu;F.Cu;In2.Cu;In3.Cu;In4.Cu
- Unfilled-zone ratsnest: 518 -> 510
- Ratsnest edges closed: 8
- CFG[2:0] straps and PROGRAMN/INITN/DONE pulls: PASS
- PROGRAM pushbutton and recovery-header PROGRAMN: PASS
- Flipped pull-resistor target stubs use physical B.Cu.
- In1.Cu remains the solid primary ground plane.

## Blocking review

- Configuration sampling and pull-value review remain required.
- Any In4.Cu use is provisional and requires return-path review.
- In2.Cu configuration routes require HDMI/SFP crosstalk review.
- Recovery JTAG TCK/TMS/TDI/TDO routing remains open for phase 4.
- Canonical promotion and KiCad DRC remain release gates.
