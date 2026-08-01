# FPGA decoupling option study

Status: **no global placement found within the bounded direct-per-ball search; canonical board unchanged**.

## Assumptions

- 57 x 100 nF bypass capacitors remain, one per VCC, VCCAUX, and VCCIO ball.
- 0201 uses the KiCad nominal 0201 courtyard and pads with ordinary external vias.
- 0402 via-in-pad places the assigned rail via in pad 1 and a 0.45/0.20 mm GND via in pad 2.
- Every via under a capacitor pad is filled and copper capped; conductive versus non-conductive fill is not selected here.
- Maximum ordinary pad-to-via connection: 2.00 mm.
- Track/clearance model: 0.20/0.10 mm.
- Search retains up to 48 candidates per reference and option.

## Results

- 0201 individual feasibility: 57/57 references; 5643 raw candidates.
- 0402 filled/capped via-in-pad individual feasibility: 55/57 references; 81 raw candidates.
- Pure 0201_STANDARD: bounded search exhausted; nodes=250000; bounded search exhausted after 250000 nodes; maximum depth 34/57; blocked reference C42
- Pure 0402_FILLED_CAPPED_VIP: infeasible: missing individual candidates; nodes=0; no candidates for C29, C79
- Preferred-0201 hybrid search: bounded search exhausted; nodes=250000; bounded search exhausted after 250000 nodes; maximum depth 34/57; blocked reference C42
- Hybrid selection: 0 x 0201 and 0 x 0402 filled/capped via-in-pad.

## Decision gate

Lattice FPGA-TN-02038-2.0 recommends 0201 as the preferred package for 0.1 uF bypassing and 0402 as next best. The generated hybrid is therefore ordered to prefer 0201. Do not update the schematic BOM or canonical PCB until an assembler confirms 0201 capability and a fabricator confirms the filled/capped via geometry, aspect ratio, fill type, cap thickness, and finished tolerances.

The direct one-capacitor-to-one-ball-via placement model is now the limiting assumption. The next layout study must retain the Lattice capacitor count while allowing nearby capacitors to couple through short local power/ground plane entries rather than requiring a unique direct trace to every ball dogbone.

This is a geometric feasibility study. It does not replace PDN impedance analysis, plane spreading-inductance review, or assembly/fabricator DFM.
