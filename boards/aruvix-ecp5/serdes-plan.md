# Rev-A SERDES and SFP+ plan

Decision date: 2026-07-10.

## Scope

Rev A enables DCU0 channel 0 and routes one full-duplex link to an SFP+ cage.
The standalone AruviX computer does not depend on this link: boot, HDMI, UART,
microSD, keyboard, and UI must work with the cage empty and the DCU powered
down in the bitstream.

The SFP+ interface uses the Amphenol ExpressPort `UE76A205000T` connector and
`U77A1618200T` 1x1 cage. The family is rated beyond the FPGA's 5 Gb/s limit.
It does not make this a 10GbE port. The initial validation target
is generic 8b10b loopback at 1.25 Gb/s, followed by a 1 Gb Ethernet/SGMII-class
link. Higher rates are later validation milestones.

## Frozen FPGA connections

| Board signal | FPGA function | Ball |
| --- | --- | --- |
| SFP_TX_P | HDTXP0_D0CH0 | AD7 |
| SFP_TX_N | HDTXN0_D0CH0 | AD8 |
| SFP_RX_P | HDRXP0_D0CH0 | AF6 |
| SFP_RX_N | HDRXN0_D0CH0 | AF7 |
| SERDES_REFCLK_P | REFCLKP_D0 | AF12 |
| SERDES_REFCLK_N | REFCLKN_D0 | AF13 |
| SFP_TX_DISABLE | PB107A / Bank 4 | AA22 |
| SFP_TX_FAULT | PB107B / Bank 4 | AA23 |
| SFP_RX_LOS | PB110A / Bank 4 | AB24 |
| SFP_MOD_ABS | PB110B / Bank 4 | AA24 |
| SFP_I2C_SCL | PB112A / Bank 4 | AB25 |
| SFP_I2C_SDA | PB112B / Bank 4 | AA25 |

The SFP management pins use 3.3 V Bank 4. `SFP_TX_DISABLE` must default high
through an external pull-up so an unconfigured FPGA cannot enable the optical
transmitter.

## Schematic and layout requirements

- DCU0 VCCA0, VCCAUXA0, channel-0 VCCHTX, and channel-0 VCCHRX have separate
  120 Ohm-at-100-MHz ferrite filters with 10 uF bulk capacitance and 100 nF
  per supply ball. The frozen bead is Murata `BLM21PG121SZ1D`.
- Unused DCU supply groups use mutually exclusive DNP power/ground straps;
  the default assembly leaves both open pending Lattice clarification.

- The DCU0 reference clock is a SiTime
  `SIT9121AI-2B3-25S125.000000`: 125 MHz, 2.5 V LVDS, and 0.6 ps typical
  integrated phase jitter. Configure the ECP5 `refck_rterm` for 100 Ohm.
- Route TX, RX, and reference-clock pairs at 100 Ohm differential impedance,
  without test-point stubs or layer changes unless necessary.
- Route FPGA TX/RX directly to the connector. Standard SFP/SFP+ modules
  provide internal AC coupling; module selections without internal coupling
  require a renewed interface review.
- VccT and VccR use independent 120 Ohm-at-100-MHz ferrite filters with 10 uF
  and 100 nF local capacitance. Include module inrush in the 3.3 V load budget.
- Keep the cage and its high-speed pairs at the board edge and away from HDMI,
  switching regulators, and oscillator harmonics.
- Connect the cage shield using the chassis/ground strategy selected during
  EMC review rather than treating shield pins as ordinary signal ground pins.
- Use a six-layer impedance-controlled PCB. The initial stack target is signal,
  ground, signal, power, ground, signal; finalize dielectric thickness and
  trace geometry with the fabricator.
- Do not add probing pads to the 5 Gb/s pairs. Validate with internal loopback,
  module diagnostics, and appropriate external test equipment.

## Before fabrication

- Obtain Lattice clarification for the conflicting unused-DCU guidance in
  FPGA-TN-02038-2.1, FPGA-TN-02206-1.8, and FPGA-TN-02077-3.3. Until then,
  preserve mutually exclusive power/ground/open population options on the
  disputed unused-DCU nets.
- Build and place-route a minimal DCUA loopback design with the open-source
  flow before freezing the high-speed schematic.
- Verify the provisional KiCad connector/cage footprint against both Amphenol
  manufacturing drawings before placement or fabrication release.
- Run a dedicated schematic review of every VCCA, VCCAUXA, VCCHTX, VCCHRX,
  REFCLK, RX, and TX ball against `pinout/u1-ball-map.csv`.

## Primary references

- Lattice ECP5/ECP5-5G SERDES/PCS User Guide, FPGA-TN-02206-1.8:
  <https://www.latticesemi.com/view_document?document_id=50463>
- Lattice ECP5/ECP5-5G Hardware Checklist, FPGA-TN-02038-2.1:
  <https://www.latticesemi.com/view_document?document_id=50482>
- Lattice Electrical Recommendations for SERDES, FPGA-TN-02077:
  <https://www.latticesemi.com/view_document?document_id=20815>
