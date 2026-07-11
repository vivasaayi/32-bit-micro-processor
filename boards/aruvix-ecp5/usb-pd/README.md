# TPS25751A configuration workflow

`profile.json` is the reviewable Rev-A requirements source. It is not an
import file for TI's customization tool. The TI-generated settings JSON and
full-flash binary remain release artifacts and do not exist yet.

## Enter the configuration

Use TI's USB-C PD Application Customization Tool and select `TPS25751A`,
variant D. Enter these requirements and cross-check them against
`profile.json`:

- Sink-only power role and UFP/device data role; USB 2.0 High Speed enabled.
- One fixed sink PDO: 5 V at 3 A. Do not add 9 V, 15 V, 20 V, PPS, AVS, or EPR.
- Minimum and maximum auto-negotiate voltage: 5 V with both auto-compute
  options disabled.
- Minimum required power and capability-mismatch power: 15 W.
- Maximum current: 3 A. Keep capability mismatch reporting enabled and disable
  the sink path on a capability mismatch.
- Disable power-role, data-role, and VCONN swaps. Disable source capabilities,
  BC1.2, and liquid detection.
- Keep VID and PID at their prototype placeholders only for bench bring-up.
  Allocate production identity values before any commercial release.

Save the GUI settings as `aruvix-ecp5-tps25751a.settings.json`. Then choose
**Export > Generate full flash binary for EEPROM config** and save
`aruvix-ecp5-tps25751a.full-flash.bin`. Do not substitute a low-region or
patch-only image. The GUI's Flash To Device action targets TI evaluation
hardware and is not the custom-board programming path.

## Program a blank U10

An empty EEPROM cannot be programmed by the TPS25751A. Use this first-board
procedure:

1. Validate the exported file with `verify_eeprom_image.py`.
2. Attach a known USB-C source to J3. This powers U9 and U10 from raw VBUS;
   SafeMode keeps `+5V_PROTECTED` off while the image is absent.
3. Connect a 3.3 V logic-level I2C programmer to J9: pin 1 SCL, pin 2 SDA,
   pin 3 GND. Do not inject power through J9.
4. Confirm U10 responds at 7-bit address `0x50`, then write the complete image
   starting at EEPROM offset zero.
5. Read back at least the written image length and compare it with:

   ```sh
   python3 verify_eeprom_image.py aruvix-ecp5-tps25751a.full-flash.bin \
     --readback u10-readback.bin
   ```

6. Remove the programmer, power-cycle J3, and verify the negotiated contract
   before measuring `+5V_PROTECTED`.

## Bench acceptance

The protected output must stay off with no source, an implicit/default-current
source, or a 1.5 A source. It may turn on only after a 5 V/3 A contract. Test a
multi-PDO source and confirm the negotiated voltage remains 5 V. Also confirm
detach shuts the path off and USB JTAG/UART data works while the board is
powered through the same receptacle.

## References

- <https://www.ti.com/product/TPS25751A>
- <https://www.ti.com/lit/ds/symlink/tps25751a.pdf>
- <https://www.ti.com/tool/USBCPD-APPLICATION-CUSTOMIZATION-TOOL>
- <https://www.ti.com/lit/an/sdaa265/sdaa265.pdf>
