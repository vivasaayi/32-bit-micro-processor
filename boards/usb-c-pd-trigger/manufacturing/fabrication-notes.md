# Prototype fabrication and assembly notes — rev 0.1

These notes are part of the prototype package. They do not replace the PCB
fabricator's capability review, an assembly drawing, or an approved production
traveler.

## Bare PCB

- Finished board: 105.0 mm x 75.0 mm, rectangular outline, 1.60 mm nominal.
- Four copper layers: `F.Cu / In1.Cu / In2.Cu / B.Cu`.
- Material: FR-4, Tg >= 150 °C.
- Copper: 35 µm (1 oz) finished copper on all four layers minimum.
- Finish: ENIG; green LPI solder mask; white silkscreen.
- Controlled impedance: none specified. D+/D- are used only for legacy charger
  detection and are not exposed as a data port.
- Minimum design geometry represented in the release data: 0.15 mm routed
  track, 0.10 mm copper clearance, 0.45/0.20 mm finished via/drill.
- Do not tent connector, power-transfer, or thermal vias unless explicitly
  shown by the mask data. Do not add copper thieving inside connector keepouts.
- Fabricator must run netlist comparison against the included IPC-D-356 file.
- No panelization or breakaway rails are defined. Panel engineering remains the
  assembler's responsibility and must preserve unobstructed access at J1/J4.

## Core automated assembly

- Populate the `CORE_SMT` BOM only. `J3`, `J5`, `J6`, `R16`, `R21`, `R23`,
  `D7`, and all `TP*` items are excluded/DNP for the core build. `R16/R21/D7`
  are mandatory DNP: populating the legacy network can overvoltage the 5 V
  recommended / 6.5 V absolute-maximum eFuse `FLT` pin at a high-voltage PDO.
- `J1` (GCT USB4105-GF-A-120), `J2`, and `J4` are tape-and-reel parts intended
  for automated placement.
- J1 has four through-hole shell stakes. GCT identifies USB4105 as compatible
  with pin-in-paste, but the generated standard paste Gerber contains only the
  SMT-tail apertures. The assembler must calculate and document the required
  stake-hole paste volume, then use stencil overprint or controlled jet
  dispensing. Do not run production volume until first-article solder fill,
  voiding, coplanarity, and connector retention are accepted.
- J4's two power contacts are SMT. Its two `MP` holes accept the Molex metal
  retention clips and must be fabricated exactly as the drill data specifies.
- Use no-clean lead-free SAC305 unless the assembler documents an equivalent
  qualified process. Observe every component's moisture sensitivity and reflow
  limits.
- AOI must verify polarity for populated D1-D6, U1/U2 pin 1, Q1 orientation,
  both output connector pins, and all DNP locations including D7. X-ray U1,
  U2, and D1 on first articles.
- Programmed/firmware operations: none.

## Prototype release limits

- The package is suitable only for prototype quotation and first articles.
- Do not apply USB-IF, CE, FCC, UL, NRTL, or other certification marks.
- Do not release product volume until every OPEN item in the QA report is
  closed, including selector timing, PD interoperability, 3 A thermal soak,
  short circuit, reverse backfeed, ESD/surge, and connector solder validation.
