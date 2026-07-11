# AruviX ECP5-5G Rev-A stackup and DFM request

Please review the following prototype PCB and provide a written stackup,
manufacturability recommendation, and quotation.

## Prototype summary

- Board: AruviX ECP5-5G Rev-A FPGA platform.
- Provisional outline: 100 x 70 mm.
- Requested quantity: quote 5 and 10 bare boards; separately quote three
  assembled prototypes when final BOM/placement data are supplied.
- Target: six copper layers, nominal 1.6 mm finished thickness, ENIG.
- FPGA: Lattice `LFE5UM5G-85F-8BG554I`, CABGA554, 23 x 23 mm body,
  0.8 mm pitch, 0.4 mm nominal copper lands.
- Fine-pitch power device: TI TPS25751AD in REF0038A WQFN-38 with two exposed
  thermal lands.
- Interfaces: USB 2.0 at 90 ohm differential; HDMI/DVI, SFP+/DCU, and LVDS at
  100 ohm differential; maximum SFP+ lane rate 5 Gb/s.
- Power: USB-C 5 V / 3 A protected input, three local 3 A buck converters,
  FPGA core/auxiliary/I/O rails, and filtered SERDES rails.

## Requested engineering response

1. Propose the exact six-layer production stackup and populate every field in
   the attached `stackup-request.md` table.
2. Provide 90-ohm, 100-ohm, and 50-ohm trace geometry using your production
   materials and solder-mask model.
3. Recommend the lowest-risk CABGA554 escape:
   - conventional dogbone using your standard mechanical via process; and
   - filled/capped via-in-pad as a separately priced option.
4. Confirm solder-mask registration, minimum mask web, and whether the BGA
   lands should be NSMD or SMD for your process.
5. State controlled-impedance tolerance, coupon construction, and whether
   measured coupon results are included with the shipment.
6. State bare-board electrical-test coverage and the available X-ray/AOI
   inspection for CABGA554 and WQFN assembly.
7. Identify any design-rule or material choice that would unnecessarily raise
   risk, cost, or lead time before layout begins.

The design has not entered routing. We want to adopt your real process rules
before freezing BGA fanout, netclasses, or high-current geometry. Please do not
substitute a generic web-calculator stackup without identifying the production
materials and tolerances.
