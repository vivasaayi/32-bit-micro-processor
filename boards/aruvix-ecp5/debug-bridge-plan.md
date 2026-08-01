# FT2232H debug bridge contract

Rev A uses one `FT2232HL-REEL` as a board-resident USB debug bridge. Channel A
is an MPSSE JTAG adapter and channel B is the FPGA console UART. The direct
2x5 recovery header remains available when the USB bridge is absent or held in
reset.

## Frozen capture

- U6: FTDI `FT2232HL-REEL`, LQFP-64.
- U7: Microchip `93LC56B-I/SN`, fixed 16-bit Microwire organization.
- Y2: Abracon `ABM8-12.000MHZ-B2-T`, with provisional 27 pF C0G loads.
- J3: GCT `USB4105-GF-A`, USB 2.0-only 16-pin Type-C receptacle.
- U8: ST `USBLC6-2SC6` low-capacitance D+/D- ESD protection.
- CC1/CC2 terminate inside the `TPS25751ADREFR`; no discrete 5.1 kOhm
  pull-downs remain on the debug sheet.
- R60/R61: 27 ohm USB PHY series resistors placed at U6.
- R50-R53: 33 ohm channel-A JTAG isolation resistors.
- R54/R55: 33 ohm channel-B UART isolation resistors.

Channel A and recovery header J2 share the FPGA JTAG nets through R50-R53.
When an external adapter drives J2, keep the FT2232H unpowered or asserted in
reset so that two active drivers cannot contend on TCK, TMS, or TDI.

U6 VREGOUT supplies only the `FTDI_1V8` VCORE pins and their local bypass
network. All FTDI I/O banks and VREGIN use `+3V3`. Unused FTDI bus and status
pins are intentionally marked no-connect.

## USB power boundary

J3 is now frozen as the shared debug-data and board-power port. Raw connector
VBUS is `USB_VBUS_RAW`; CC1/CC2 and raw VBUS continue to the dedicated PD
power sheet and the `TPS25751ADREFR`. Only the controller's post-contract PPHV
output connects to `+5V_PROTECTED`.

The input contract is fixed at USB-C PD 5 V / 3 A. See `usb-power-plan.md` for
the SafeMode, EEPROM-image, capture, and verification requirements. Do not
bridge raw VBUS to `+5V_PROTECTED` as a schematic shortcut.

## Layout constraints

- Route J3 to U8 to R60/R61 to U6 as a continuous 90 ohm differential pair.
- Put U8 immediately behind J3 and R60/R61 immediately beside U6.
- Avoid test points, stubs, plane splits, and vias where practical on D+/D-.
- Bond `CHASSIS_GND` to digital ground only through the final enclosure/EMC
  strategy; it is intentionally separate in the current schematic.
- Recalculate the Y2 load capacitors from the final crystal load capacitance,
  measured stray capacitance, and placement.

## Remaining sign-off gates

- Verify the GCT footprint against the current USB4105 mechanical drawing.
- Review FTDI self-powered attach/reset requirements against the chosen VBUS
  policy.
- Program and read back the EEPROM configuration on a prototype.
- Verify recovery through J2 with the FT2232H held inactive, then verify the
  onboard channel-A path separately.
- Exercise channel-A JTAG and channel-B UART concurrently.
