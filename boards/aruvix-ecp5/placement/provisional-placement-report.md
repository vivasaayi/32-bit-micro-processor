# Provisional placement report

Status: **complete assumption-driven footprint placement; not routed and not
approved for fabrication**.

- Total footprints: 296
- Explicit major anchors: 25
- Rule-placed local footprints: 271
- Front-side footprints: 90
- Back-side footprints: 206
- Reserved assigned-signal dogbone sites: 56
- Reserved controlled-pair dogbone sites: 10
- Reserved controlled-pair corridor keepouts: 1
- Reserved power/ground dogbone sites: 229
- Unplaced footprints: 0
- Unlocked footprints: 0

## Placement blocks

| Block | Count | Side | Anchor | Region (mm) |
| --- | ---: | :---: | --- | --- |
| FPGA core decoupling | 69 | B | U1 | 136.0, 102.0 to 164.0, 130.0 |
| 25 MHz clock | 4 | B | Y3 | 129.0, 96.0 to 138.0, 110.0 |
| 125 MHz reference clock | 3 | B | Y1 | 144.0, 128.0 to 159.0, 141.0 |
| SFP supply and controls | 14 | B | J1 | 129.0, 131.0 to 148.0, 150.0 |
| DCU filtered rails | 18 | B | U1 | 128.5, 100.0 to 149.0, 145.0 |
| 3.3 V regulator | 6 | F | U2 | 169.0, 96.0 to 192.0, 110.0 |
| 1.2 V regulator | 6 | F | U3 | 169.0, 106.0 to 192.0, 120.0 |
| 2.5 V regulator | 6 | F | U4 | 169.0, 116.0 to 192.0, 132.0 |
| Power supervision | 6 | B | U4 | 169.0, 130.0 to 193.0, 150.0 |
| Boot and configuration | 15 | B | U5 | 160.0, 117.0 to 178.0, 140.0 |
| JTAG pulls | 4 | B | J2 | 174.0, 134.0 to 193.0, 150.0 |
| FTDI clock and USB series | 4 | F | Y2 | 129.0, 95.0 to 138.0, 103.0 |
| FTDI local support | 20 | B | U6 | 116.0, 80.0 to 138.0, 102.0 |
| USB-C PD local support | 14 | B | U9 | 100.0, 89.0 to 119.0, 116.0 |
| Unused DCU options | 16 | B | U1 | 150.0, 100.0 to 170.0, 145.0 |
| LED bank | 16 | F | J4 | 155.0, 90.0 to 169.0, 102.5 |
| HDMI support | 18 | F | J4 | 136.0, 89.0 to 164.0, 103.0 |
| PS2 support | 9 | F | J6 | 169.0, 89.0 to 194.0, 101.0 |
| microSD support | 13 | B | J5 | 149.0, 128.0 to 179.0, 150.0 |
| PMOD A support | 2 | B | J7 | 180.0, 91.0 to 194.0, 113.0 |
| PMOD B support | 2 | B | J8 | 180.0, 116.0 to 194.0, 142.0 |
| User controls | 6 | B | J6 | 149.0, 80.0 to 194.0, 101.0 |

## Required review before routing

- Confirm all connector and SFP cage overhangs against manufacturer drawings.
- Review bottom-side assembly access, especially user controls and test points.
- Reorder bypass capacitors by actual U1 rail-ball proximity during BGA fanout.
- Check regulator orientation and switch-loop geometry before drawing copper.
- Re-run placement after every anchor or block-region edit; generation rejects
  same-side body overlaps and bottom-side conflicts with drilled anchor pads.
- Do not interpret this placement as routing, impedance, thermal, or DFM approval.
