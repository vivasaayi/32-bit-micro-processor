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
- R58/R59: independent 5.1 kOhm CC1/CC2 sink pull-downs.
- R60/R61: 27 ohm USB PHY series resistors placed at U6.
- R50-R53: 33 ohm channel-A JTAG isolation resistors.
- R54/R55: 33 ohm channel-B UART isolation resistors.

U6 VREGOUT supplies only the `FTDI_1V8` VCORE pins and their local bypass
network. All FTDI I/O banks and VREGIN use `+3V3`. Unused FTDI bus and status
pins are intentionally marked no-connect.

## USB power boundary

`USB_DEBUG_VBUS` presently feeds only the USB ESD clamp reference and denotes
cable presence. It is deliberately not connected to `+5V_PROTECTED`. This
keeps the debug-data design independent of the unresolved board input-current
and USB-C power policy.

Before fabrication release, choose and capture one of these policies:

1. Self-powered debug port: keep VBUS isolated from board power and add the
   required attach/reset behavior review for a self-powered FT2232H design.
2. Shared power/data port: qualify Type-C current, add input protection and
   reverse-current control, then connect the protected result to the main 5 V
   power tree.

Do not bridge `USB_DEBUG_VBUS` to `+5V_PROTECTED` as a schematic shortcut.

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
- Exercise channel-A JTAG and channel-B UART concurrently.
