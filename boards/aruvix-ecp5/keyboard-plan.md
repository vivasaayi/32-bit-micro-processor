# PS/2-fallback keyboard contract

Rev A exposes a USB Type-A receptacle that is electrically wired as a legacy
PS/2 keyboard port. It is not a USB host and contains no USB PHY or USB stack.

## Compatibility boundary

Only keyboards that implement native passive PS/2 fallback can work on J6.
Many modern USB-only keyboards do not implement this mode. The keyboard must
be explicitly tested for passive USB-to-PS/2 adapter compatibility before it
is treated as supported hardware.

The standard passive-adapter mapping is frozen as:

- USB pin 2, D-: PS/2 Data.
- USB pin 3, D+: PS/2 Clock.
- USB pin 1, VBUS: protected 5 V keyboard supply.
- USB pin 4: digital ground.

## Capture

- J6: Wurth Elektronik `614004134726`, Type-A receptacle.
- F3: Bourns `MF-PSMF050X-2`, 500 mA resettable 5 V protection.
- C129/C130: local 10 uF and 100 nF supply bypassing.
- R69/R70: 4.7 kohm pull-ups from PS/2 Clock/Data to 3.3 V.
- R71/R72: 100 ohm input damping before the FPGA.
- D13/D14: TI `TPD1E05U06DYA` connector-side ESD protection.
- E24: `PS2_CLK`; E26: `PS2_DAT`.
- Connector shell: `CHASSIS_GND` pending the final enclosure bond strategy.

The initial HDL treats both signals as inputs. A future host-to-keyboard
command path would require verified open-drain behavior and bidirectional FPGA
constraints; it must not drive a push-pull high level onto either PS/2 line.

## Bring-up

- Label the physical port `PS/2 KEYBOARD ONLY`, not `USB`.
- Test with a known dual-protocol keyboard through a passive adapter first.
- Verify idle high levels at the FPGA side of R71/R72.
- Capture clock and data during keyboard power-up and scan-code transmission.
- Confirm the 5 V branch current and PTC drop with keyboard LEDs enabled.
