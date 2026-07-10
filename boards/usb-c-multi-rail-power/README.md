# USB-C four-rail power module

## Purpose

A USB-C PD-powered module providing four simultaneous regulated rails for
future digital and FPGA boards:

- 1.1 V
- 1.8 V
- 3.3 V
- 5 V

## Proposed architecture

This is not one buck converter with four outputs. The initial architecture uses
a PD front end and four independently regulated channels:

```text
USB-C -> PD sink (request 12 V or 15 V) -> protected intermediate bus
                                      |-> buck A -> 5.0 V
                                      |-> buck B -> 3.3 V
                                      |-> buck C -> 1.8 V
                                      `-> buck D -> 1.1 V
```

Requesting an intermediate bus above 5 V is necessary for a true buck-only 5 V
channel. A 5 V-only USB source cannot maintain a regulated 5 V rail through a
normal buck stage. A later revision could use buck-boost conversion if operation
from non-PD 5 V sources is required.

The leading regulator choice is four TI TPSM843321 3 A synchronous buck modules.
Each includes its inductor, supports a 3.8-18 V input, and has enable plus a
configurable power-good/soft-start function. Its QFN package suits automated
assembly and removes four external-inductor sourcing/layout variables.

## Required current budget

| Rail | Continuous current | Peak current | Ripple/noise limit | Sequencing |
| --- | ---: | ---: | ---: | --- |
| 1.1 V | 3 A design capacity | 3 A | 20 mV p-p target | Configurable EN/PG |
| 1.8 V | 3 A design capacity | 3 A | 20 mV p-p target | Configurable EN/PG |
| 3.3 V | 3 A design capacity | 3 A | 30 mV p-p target | Configurable EN/PG |
| 5.0 V | 3 A design capacity | 3 A | 50 mV p-p target | Configurable EN/PG |

For an FPGA-oriented module, the 1.1 V rail may have the most demanding load
transients even when another rail has more connected peripherals.

## Sequencing and control

- Each rail gets enable and power-good access.
- Default sequencing will be selected only after choosing the target FPGA
  family; FPGA vendors impose device-specific ramp and sequencing rules.
- Provide a master enable and a fault indication.
- Provide per-rail test points and optional current-measurement shunts/links.
- Use individual output connectors plus a combined keyed system connector only
  after the downstream board interface is defined.

## Power-budget equation

The requested PD input power must cover all output rails plus conversion loss:

`P_in >= sum(V_rail * I_rail / efficiency_rail) + front_end_loss`

At 3 A on all four rails, the output is 33.6 W. Allowing for conversion and
front-end loss, the baseline input contract is **15 V at 3 A (45 W)**. This
leaves useful margin while staying within a 3 A cable path.

## Remaining system decisions

- Standalone generic module or power supply for a particular FPGA family/part.
- Fixed 15 V/3 A preferred PD request with safe fallback/fault handling.
- Operation from 5 V-only USB-C sources (requires a changed 5 V architecture).
- Final board dimensions, mounting holes, and keyed downstream connector.

## Breadboard and output interfaces

- One 2-pin pluggable terminal per rail for 2-3 A testing.
- Optional dual 2.54 mm pins per rail and multiple GND pins for logic probing
  and light-load breadboard experiments.
- A separate 2.54 mm control header exposes master enable, each rail enable,
  each power-good output, and GND.
- Headers and terminal blocks may be DNP during SMT assembly and fitted later.
- Full-load testing must bypass solderless breadboards and Dupont jumpers.

## Design review checklist

- [x] Set 3 A design capacity for each rail and a 15 V/3 A input target.
- [x] Select TPSM843321 as the leading common regulator module.
- [ ] Select the target FPGA family and sequencing rules, if applicable.
- [x] Calculate total output power and select a 15 V/3 A preferred PD contract.
- [ ] Select and simulate/validate all four regulator channels.
- [ ] Calculate feedback dividers, input/output capacitors, switching settings,
  and losses for each integrated-inductor module.
- [ ] Capture schematic and run ERC.
- [ ] Review power-stage footprints against manufacturer drawings.
- [ ] Complete PCB layout, thermal review, and DRC.
- [ ] Validate startup, shutdown, faults, ripple, and load transients on hardware.
- [ ] Generate and inspect fabrication outputs.

## Primary references

- Hynetek HUSB238A product page and datasheet for the PD front end.
- Regulator manufacturer datasheets and design tools after current selection.
- Target FPGA hardware-design and power-sequencing documentation.
