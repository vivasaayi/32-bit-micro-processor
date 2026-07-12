# USB-C power-input contract

Status: **schematic baseline and first TI-generated PD image captured; EEPROM readback and checklist review pending**.

## Decision

J3 is the shared USB 2.0 debug-data and board-power receptacle. Rev A is a
USB-C PD **sink only** and accepts exactly one operating contract:

| Parameter | Rev-A value |
| --- | --- |
| System input | 5 V nominal only |
| Required contract | 5 V, 3 A minimum (15 W) |
| Accepted higher-voltage PDOs | None |
| Unsupported sources | USB-A adapters, a computer port, or any Type-C source unable to establish 5 V / 3 A |
| Board-side output | `+5V_PROTECTED` only after a valid contract |

The existing buck tree is a 5 V input design. It must never be exposed to a
9 V, 15 V, or 20 V PDO. A weak USB source must also not be allowed to start a
15 W FPGA board at its default Type-C current.

## Selected implementation

Use TI `TPS25751ADREFR` (38-pin WQFN) with a dedicated 64-Kbyte I2C
configuration EEPROM at address `0x50` (`24LC512-I/SN`),
operating as a sink-only UFP. Configure its SafeMode behavior and its generated
PD patch so the sink path remains off until it has loaded the image and a
5 V / 3 A contract is accepted. Use only the fixed 5 V / 3 A sink PDO in the
configuration image.

The `TPS25751A` is the current PD3.2 revision of the family. It has an
integrated 20 V / 5 A protected bidirectional path in the `D` variant and a
configuration flow designed around a generated image and EEPROM. Its SafeMode
option prevents the board from being powered by an insufficient implicit
Type-C contract.

The earlier `TPS25730A` was considered and rejected: its strap-only
configuration cannot request a strict 5 V-only PD contract from a source that
also offers higher voltages. It would therefore be unsafe ahead of the
existing 5 V-only buck tree.

## Required schematic topology

```
J3 VBUS -> USB_VBUS_RAW -> TPS25751AD protected sink path -> +5V_PROTECTED
J3 CC1/CC2 -> TPS25751AD CC1/CC2
J3 D+/D- -> USBLC6-2SC6 -> FT2232H
TPS25751AD I2Cc controller bus -> dedicated configuration EEPROM
TPS25751AD I2Cc controller bus -> J9 SCL/SDA/GND programming header
```

The controller owns CC termination and PD signaling. The EEPROM must be at
least 36 Kbytes; the selected 64-Kbyte device leaves margin for the generated
patch. R58/R59 have been removed from the FT2232H debug sheet.
`USB_DEBUG_VBUS` is now `USB_VBUS_RAW`; it remains the USB ESD-clamp reference, while the
controller's protected output is the only net allowed to join the existing
power tree. No external eFuse is required in the primary path because the
selected controller integrates the managed, protected sink path.

The captured baseline includes `TVS2200DRVR` on raw VBUS, 330 pF CC filters,
the 10 uF LDO capacitors, two 22 uF plus 100 nF on PPHV, explicit SafeMode
straps (`ADCIN1=7`, `ADCIN2=0`), I2C pull-ups, and a write-enabled EEPROM at
`0x50`. J9 exposes only `PD_EEPROM_SCL`, `PD_EEPROM_SDA`, and ground for the
initial programming operation. Source-only PP5V is intentionally unpowered.

An empty EEPROM cannot be loaded by the TPS25751A itself. For the initial
programming operation, power U9 and U10 from a known USB-C source, then attach
a 3.3 V I2C programmer to J9. Do not connect an external supply to J9. SafeMode
keeps the protected sink path off while the EEPROM is empty or invalid.

## Capture and verification gates

1. Use `usb-pd/profile.json` as the requirements source while entering the
   configuration in TI's USB-C PD Application Customization Tool.
2. Save the TI settings/VIF outputs and export **Full Flash**. A low-region or
   patch-only image is not sufficient for an initially blank U10.
3. Run `usb-pd/audit_ti_export.py` and `usb-pd/verify_eeprom_image.py` on the
   full-flash binary. The first export is
   `usb-pd/aruvix-ecp5-tps25751a_TPS25751A_FB091702/`; its full-flash image is
   22400 bytes with SHA-256
   `97ae794fb982b718ab1698ec662203301633c0e9c04a1f3debd18040fb2170de`.
4. Before release, resolve the TI-export identity and swap metadata: the VIF
   currently reports TI VID `0x451` and source-side PR-swap fields even though
   the port is consumer-only with zero source PDOs.
5. Program U10 through J9, read it back, and rerun the verifier with
   `--readback`.
6. Recheck the captured controller pinout, EEPROM, LDO/VBUS/PPHV capacitance,
   CC capacitors, I2C pull-ups, unused-pin treatment, and SafeMode straps
   against the final TI checklist and EVM before fabrication release.
7. Review the schematic against TI's current TPS25751A checklist, then verify
   it using a PD analyzer and a 5 V / 3 A-capable supply. Confirm no protected
   output is enabled with a 500 mA or 1.5 A source.
8. Run the Lattice Power Calculator after the intended image and I/O loads are
   placed and routed. If worst-case demand exceeds 15 W, revise the power
   architecture before layout rather than silently increasing the USB-C
   voltage.

## Layout rules

- Place J3, the PD controller, its VBUS/PPHV capacitors, and the USB ESD part
  within one compact board-edge power/USB region.
- Keep raw VBUS copper short, wide, and isolated from the post-contract
  `+5V_PROTECTED` distribution region.
- Connect DRAIN pins 15 and 30 directly to the DRAIN thermal pad. Use the
  recommended copper area and thermal-via array to a bottom-layer copper pour;
  this copper is electrically `PD_INTERNAL_DRAIN`, not ground.
- Use at least six parallel vias at every PPHV layer change. The generated
  exposed-pad trial keeps nine GND vias and six DRAIN vias inside their
  respective U9 pads and maintains separate bottom copper regions.
- The current C140/C141/C142 placement has six selected off-pad PPHV escape
  sites after excluding component envelopes, thermal regions, and different-net
  pad/via conflicts. A filled plane trial connects these capacitors to U9 pad
  20 through six vias at both layer changes while retaining DRAIN/GND isolation.
  Its distributed geometry remains less compact than TI's reference layout.
- Coordinate C135 and every part directly on `USB_VBUS_RAW` with the selected
  surge requirement and the TVS2200 maximum clamping voltage. C135 is presently
  specified as 4.7 uF, 25 V; select its final voltage rating and MPN during the
  protection review. C140/C141 are on the protected PPHV output and are not the
  raw-VBUS surge capacitors.
- Route CC1 and CC2 directly to the controller with no stubs and the
  controller-recommended capacitance at the pins.
- Preserve the existing 90-ohm differential USB 2.0 path from J3 through U8
  and R60/R61 to the FT2232H.
- Do not populate or route an alternate power source to `+5V_PROTECTED` in
  Rev A without a separate power-mux/reverse-current review.

## Primary references

- TI TPS25751A product page and data sheet:
  <https://www.ti.com/product/TPS25751A>
- TI TPS25751 data sheet (SafeMode and EEPROM configuration flow):
  <https://www.ti.com/lit/ds/symlink/tps25751a.pdf>
- TI USB-C PD Application Customization Tool:
  <https://www.ti.com/tool/USBCPD-APPLICATION-CUSTOMIZATION-TOOL>
- TI USB-PD auto-negotiate sink configuration guide:
  <https://www.ti.com/lit/an/sdaa265/sdaa265.pdf>
- TI TPS25730A data sheet (rejected 5 V-only alternative):
  <https://www.ti.com/lit/ds/symlink/tps25730a.pdf>
