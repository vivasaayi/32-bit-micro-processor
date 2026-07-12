# Prototype-0 assembly variants

Status: **generated population intent; not an orderable BOM**.

All variants use the same PCB fabrication data. `assembly-variants.csv`
controls population only; manufacturer ordering codes, approved alternates,
quantities, and distributor/fabricator part matching remain release gates.

| Variant | Populated references | Purpose |
| --- | ---: | --- |
| P0-A power | 46 | USB-C PD, regulators, sequencing, and rail measurement without U1 |
| P0-B minimum FPGA | 209 | P0-A plus U1, configuration, clocks, direct/USB JTAG, UART, and local UI |
| P0-C full | 279 | Every non-DNP baseline feature |

P0-B intentionally powers the captured DCU0 analog rails and keeps the
R8/R12 unused-DCU straps populated even when its first bitstream does not
exercise SFP+. J1, the SFP support circuit, and Y1 are reserved for P0-C.

Baseline DNP parts remain DNP in all three variants. Any assembly-house
variant export must be diffed against this file before ordering.
