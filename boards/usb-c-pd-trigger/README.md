# Selectable USB-C PD trigger

## Purpose

A power-only USB Type-C Power Delivery sink board that negotiates a selected
fixed supply voltage and exposes the negotiated VBUS through a protected output.

## Proposed architecture

```text
USB-C receptacle
      |
CC1/CC2 -> HUSB238A PD sink controller <- rotary voltage selector
      |
VBUS -> input protection -> controlled power path -> output connector
                                      |
                               voltage/status LEDs
```

The proposed controller is the Hynetek HUSB238A because it supports autonomous
sink operation and hardware-configurable fixed PDO requests without firmware.
The exact orderable suffix and pin-strap resistor values will be frozen from the
selected datasheet revision during schematic capture.

## User interface

A 1-pole, 5-position rotary selector connects one precision resistor from
`SNK_VSET` to ground:

| Selector | `SNK_VSET` resistance | Preferred voltage |
| ---: | ---: | ---: |
| 1 | 0 Ohm | 5 V |
| 2 | 3.00 kOhm, 1% | 9 V |
| 3 | 6.04 kOhm, 1% | 12 V |
| 4 | 11.0 kOhm, 1% | 15 V |
| 5 | 19.1 kOhm, 1% | 20 V |

`SNK_ISET` uses 21.0 kOhm, 1%, for a preferred 3 A request. The selected
voltage is a preferred ceiling: the actual contract depends on the source PDOs,
and the board must indicate or measure actual VBUS rather than trusting the
knob label.

Unsupported selections must fall back safely; an attached supply is never
assumed to offer every voltage. The output remains disconnected until the
controller reports an acceptable contract and the negotiated VBUS is within
the permitted window.

The first revision targets conventional fixed PDOs. PPS and USB PD 3.1 EPR are
out of scope unless explicitly requested.

## Protection and measurement

- USB-C receptacle rated for the maximum intended voltage/current.
- TVS protection selected for a 20 V operating bus.
- Controlled high-side load switch/eFuse with reverse-current blocking,
  overvoltage protection, and inrush control.
- VBUS test point and resistor-divider measurement point.
- Power-good/contract LED that does not imply a particular current capability.
- Output fuse sized after the power target is selected.

## Design target

- Maximum power: 60 W class, with a 3 A cable, connector, protection, and
  copper path. A future 100 W/5 A revision would require an e-marked 5 A cable
  and a fresh protection/thermal review.
- Voltage selection: five-position rotary switch.
- Output: pluggable terminal block for power plus a parallel, optional 2.54 mm
  header for light-load breadboard experiments.
- Standalone hardware configuration only, or add an I2C header for telemetry
  and experimentation.

## Design review checklist

- [x] Select a five-position rotary control.
- [x] Use a terminal-block power output and optional breadboard header.
- [x] Set the baseline to a 60 W-class, 3 A cable path.
- [ ] Confirm optional I2C header.
- [ ] Freeze HUSB238A variant and configuration table from its datasheet.
- [ ] Calculate VBUS protection, eFuse, and inrush network.
- [ ] Capture schematic and run ERC.
- [ ] Review connector and DFN footprints against manufacturer drawings.
- [ ] Complete PCB layout, thermal analysis, and DRC.
- [ ] Test every requested voltage with unsupported-PDO and detach fault cases.
- [ ] Generate and inspect fabrication outputs.

## Primary references

- Hynetek HUSB238A product page and datasheet.
- GCT USB4105 product page and USB4105 series product specification.
- USB Type-C and USB Power Delivery specifications.
