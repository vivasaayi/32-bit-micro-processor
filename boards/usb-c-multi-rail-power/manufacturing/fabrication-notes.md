# USB-C multi-rail power — rev 0.1 fabrication notes

Release class: **engineering prototype / pre-compliance evaluation**. These
outputs do not constitute USB-IF, EMC, electrical-safety, or environmental
certification.

## PCB construction

- Finished dimensions: 115 mm × 95 mm; finished thickness: 1.6 mm.
- Four copper layers: F.Cu / In1.Cu (continuous GND) / In2.Cu (protected 15 V
  distribution plus signals) / B.Cu.
- Minimum finished copper: 35 µm (1 oz) on every layer. A 70 µm (2 oz) outer
  copper option is preferred for thermal margin but requires manufacturer DFM
  confirmation against the supplied 0.10 mm copper clearance rules.
- Surface finish: ENIG preferred for the 0.4 mm-pitch WQFN and custom B0QFN
  module lands.
- Solder mask: both sides. Silkscreen: both sides. Controlled impedance is not
  specified; the board carries USB-PD CC signaling only, not USB data.
- Minimum finished drill in this design is 0.25 mm. Observe 0.10 mm minimum
  annular ring and 0.20 mm finished-hole-to-hole web.

## Via and assembly requirements

- The four 0.25 mm thermal vias beneath each TPSM63603 module must be **resin
  filled/plugged and planarized from the component side** (IPC-4761 Type VII
  preferred) so reflow does not wick solder from the exposed ground lands.
- All remaining small vias are tented as encoded in the KiCad board settings.
- Core assembly is single-sided SMT. J2–J11 are intentionally DNP in the core
  SMT variant and may be hand-populated for laboratory use.
- Observe polarity for C7, D1, and D2. Use the centroid rotation in the supplied
  position file only after the assembler maps it to its own package convention.
- The custom TPSM63603 land pattern is based on TI's assembled BSR156A EVM pad
  geometry. Do not replace it with the historically misaligned legacy Ultra
  Librarian footprint.

## Inspection and first article

- Require solder-paste and optical inspection of U1 (0.4 mm pitch), U2–U5,
  D1, and the USB-C connector.
- X-ray U1 and one TPSM63603 on the first article to check exposed-pad voiding,
  bridges, and solder loss into vias.
- Before attaching a USB-C source, perform resistance/continuity checks from
  VBUS_RAW and PD_15V to GND and verify that all four outputs are isolated from
  one another.
- Do not release a production quantity until the bench matrix in the QA report
  passes on assembled prototypes.
