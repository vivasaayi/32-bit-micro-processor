# FPGA localized 0201 advanced-via study

Status: **no global localized placement found within the bounded search; canonical board unchanged**.

## Process assumptions

- Microvia land/drill: 0.25/0.10 mm.
- Direct option: existing rail through via filled/capped in pad 1; blind B.Cu-L5 GND microvia in pad 2.
- Stacked option: blind B.Cu-L5 microvias in both pads plus a filled stacked L5-L4 power microvia.
- L5 remains the GND reference layer with localized stacked-power-via antipads; L4 remains the power layer.
- All via-in-pad sites require copper fill/cap and assembler/fabricator approval.

## Results

- Direct individual feasibility: 55/57; 132 raw candidates.
- Direct option missing references: C70, C77.
- Stacked individual feasibility: 57/57; 23240 raw candidates.
- Global search: bounded search exhausted; nodes=250000; bounded search exhausted after 250000 nodes; maximum depth 27/57; blocked reference C20
- Selected direct rail-through-via-in-pad capacitors: 0
- Selected stacked-plane-via-in-pad capacitors: 0
- Unique GND through-via removals: 0
- Maximum plane spreading distance: not available; no global plan selected.
- Mean plane spreading distance: not available; no global plan selected.
- Perimeter-cluster comparison: 9.100-28.927 mm spreading distance.

## Release gate

This bounded search does not prove that every possible localized placement is impossible, but it does show that the current L4 region partition and retained-candidate geometry do not produce a complete plan. The canonical PCB must remain unchanged.

This study does not approve an HDI stackup. The fabricator must confirm stacked microvia capability, capture-pad dimensions, copper fill, cap thickness, aspect ratio, registration tolerance, and whether the proposed B.Cu-L5/L5-L4 stack is supported. Assembly must confirm 0201 via-in-pad paste and inspection rules. Redesign the L4 +1V2/+3V3 regions and run PDN and return-path review before another global packing attempt.
