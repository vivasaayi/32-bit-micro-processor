# Local user-interface contract

Rev A provides eight FPGA-driven status LEDs and two active-low pushbuttons.
The runtime reset button is distinct from the FPGA configuration PROGRAM
button on the sysCONFIG sheet.

## Status LEDs

- D15-D22: Kingbright `APHCM2012CGCK`, green 0805 LEDs.
- R73-R80: 330 ohm current-limiting resistors.
- LED0-LED7 are active high and sink to digital ground through the LEDs.
- FPGA balls A14, A15, A16, A17, A18, A19, A21, and A22 map to LED0-LED7.
- The LPF constrains every output as LVCMOS33 with 4 mA drive.

The nominal LED current is approximately 3-4 mA depending on forward voltage.
Do not reduce the resistor value without checking the selected LED bin, FPGA
bank current, simultaneous-switching load, and brightness requirement.

The generated minimum-boot phase-1 trial completes LED0 from U1 ball A14
through R73 and D15. Its clearance and connectivity checks pass; the other
seven LED routes and canonical-layout promotion remain open.

## Buttons

- SW2: active-low runtime `RESET_N`, FPGA ball A4.
- SW3: active-low `USER_BTN_N`, FPGA ball A5.
- R81/R82: external 10 kohm pull-ups to 3.3 V.
- C131/C132: 100 nF hardware filtering; firmware must still debounce buttons.
- SW1 on the sysCONFIG sheet remains the separate FPGA PROGRAM control.

`USER_BTN_N` is recorded as a reserved hardware assignment. It is deliberately
absent from the generated LPF until a matching `board_top` HDL port is added.
This prevents the schematic reservation from silently changing the current
bitstream interface.

## Placement

- Put the LEDs in an unambiguous LED0-to-LED7 physical order and add silkscreen
  indices that remain visible after assembly.
- Separate RESET and USER physically and label both on silkscreen.
- Keep RESET away from PROGRAM to reduce accidental FPGA reconfiguration.
- Verify LED polarity and button net idle levels during bare-board bring-up.
