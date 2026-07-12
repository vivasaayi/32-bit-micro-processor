# Prototype-0 regulator sequencing trial

Status: generated routing and connectivity trial; not fabrication approved.

- Net: `/POWER + U1 POWER BALLS/SEQ_EN`
- Trace geometry: 0.20 mm
- Via geometry: 0.45/0.25 mm
- Signal layer: B.Cu with short F.Cu endpoint stubs
- Unfilled-zone ratsnest: 544 -> 539
- Ratsnest edges closed: 5
- End-to-end references: U2, U3, U4, R7, TP5 PASS

U2 power-good now reaches both downstream regulator enable pins,
the 100 kOhm pull-up node, and TP5 without crossing the regulator
feedback geometry or using the protected-power distribution layer.

## Blocking review

- R7 pad 1 reaches the existing +5V_PROTECTED input-via array on In3.Cu.
- Startup timing and PG threshold behavior require simulation and bench testing.
- The route remains trial-only until visual review and canonical promotion.
- KiCad DRC and independent power-layout review remain release gates.
