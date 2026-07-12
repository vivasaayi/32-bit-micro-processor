# FPGA 0201 plane-coupled cluster trial

Status: **geometrically feasible fallback; electrical feasibility pending; canonical board unchanged**.

- Bypass capacitors placed: 57/57
- +1V2 south-cluster capacitors: 24
- +2V5 west-cluster capacitors: 9
- +3V3 north/east-cluster capacitors: 24
- Local copper: 114 x 0.55 mm B.Cu stubs
- New ordinary through vias: 114 x 0.45/0.20 mm
- Minimum assigned ball-dogbone to capacitor rail-via distance: 9.100 mm
- Maximum assigned ball-dogbone to capacitor rail-via distance: 28.927 mm
- Mean assigned ball-dogbone to capacitor rail-via distance: 17.671 mm
- Filled/capped via-in-pad: not used
- Existing canonical routing and placement: not modified

The local capacitor loops are short, but the rail vias are intentionally coupled to the FPGA through L4 plane regions rather than unique direct ball traces. The reported ball-to-via distance is therefore a spreading-inductance input, not a routed trace length.

The 9-29 mm spreading distances are too large to treat this as an approved high-frequency bypass solution from geometry alone. Before promotion, extend and refill the provisional L4 rail regions, verify that no cluster via is isolated, run a PDN impedance/spreading-inductance review, and obtain assembler approval for 0201 placement. The +2V5 west cluster still requires a dedicated L4 feed that does not split either ground reference plane.

The next comparison should place 0201 parts locally under the BGA using filled/capped or stacked microvia geometry. That option raises fabrication cost but directly targets the spreading-distance limitation demonstrated here.
