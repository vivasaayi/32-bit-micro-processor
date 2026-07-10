# AruviX CertusPro-NX board research

Target FPGA: `LFCPNX-100-9BBG484C` (CertusPro-NX 100K, speed grade 9,
BBG484, commercial temperature range).

Status: **parked future/commercial research**. The active rev-A board target is
now `boards/aruvix-ecp5/` so the first AruviX board can be built without a paid
FPGA tool license. The FPGA symbol, footprint, ball map, initial bank plan, and
active RTL constraints here are generated and checked, but this directory is not
the fabrication path for the first board.

## Why this is a new board

The earlier AruviX rev-A plan used the ECP5 device from ULX3S. CertusPro-NX is
not a pin-, power-, package-, primitive-, or tool-compatible replacement. The
ULX3S remains the functional reference for a standalone FPGA computer, while
the electrical design follows the CertusPro-NX data sheet, hardware checklist,
and current Lattice reference boards.

The selected device provides 96K logic cells, 3.744 Mbit EBR, 3.584 Mbit LRAM,
305 total user I/O positions (167 wide-range, 132 high-performance, and six
ADC), and eight SERDES lanes in a 19 mm, 0.8 mm-pitch package. The first
revision deliberately does not use the ADC or SERDES blocks.

## Rev-A feature baseline

| Block | Baseline | ULX3S relationship |
| --- | --- | --- |
| FPGA | LFCPNX-100-9BBG484C | Replaces ECP5; fully re-derived |
| Boot | 128 Mbit, 3.3 V QSPI NOR on sysCONFIG | Same standalone-boot concept |
| Memory | AS4C16M16SA-6TIN, 32 MB x16 SDR SDRAM, 3.3 V | Retains ULX3S-class external RAM |
| Debug | FT2232H: MPSSE JTAG + UART | Faster, standard JTAG instead of FT231X bit-bang |
| Video | DVI-compatible HDMI output, four 3.3 V pseudo-differential pairs | Retains GPDI approach; requires bench validation |
| Storage | FPGA-only microSD in SPI mode | Removes ESP32 sharing |
| Keyboard | USB-A connector carrying PS/2 clock/data | Retains ULX3S technique |
| UI | Eight LEDs, reset button, user button | Trimmed ULX3S UI |
| Expansion | Two 3.3 V PMOD ports | Smaller replacement for 2x20 GPIO headers |
| ADC/SERDES | Unused and terminated per FPGA-TN-02255 | Deferred to a later board variant |

The SDRAM is included for the Linux direction even though the current AruviX
bitstream uses internal FPGA RAM. It is reserved in the pin plan and must not be
loaded in the schematic until an SDRAM controller and Radiant timing test exist.
Alliance lists the selected 166 MHz industrial TSOP-II part as active; the wide
TSOP package is intentional because it is easier to inspect and rework than a
second fine-pitch BGA.

## Procurement snapshot

Checked 2026-07-10; re-check before ordering:

- Mouser listed 66 `LFCPNX-100-9BBG484C` devices at $134.85 each and a 40-week
  factory lead time beyond available stock.
- DigiKey listed the active `AS4C16M16SA-6TIN` SDRAM at $6.70 each with more
  than 1,600 in stock.
- Order at least one spare FPGA per assembly run. Treat moisture-sensitive BGA
  storage and bake requirements as part of the assembler quote.

## Power architecture

Input is protected 5 V. Three regulator rails are required:

| Rail | Loads | Initial regulator target |
| --- | --- | --- |
| 1.0 V | VCC, VCCECLK | 2 A synchronous buck; size after Power Calculator |
| 1.8 V | VCCAUX/AUXH, VCCIO3/4/5 | 2 A synchronous buck plus required ferrite filters |
| 3.3 V | VCCIO0/1/2/6/7, QSPI, SDRAM, FTDI I/O, board peripherals | 2 A synchronous buck; size after load budget |

Lattice specifies no mandatory rail sequence, but every monitored rail must
rise monotonically. The schematic baseline will generate 1.0 V first and use
its power-good signal to enable 1.8 V and 3.3 V, following the current
CertusPro-NX SoM reference topology. This is a design choice, not a device
requirement.

Mandatory decoupling rules from the hardware checklist:

- VCC and VCCECLK: two 10 uF bulk capacitors plus one 100 nF capacitor per pin.
- Each VCCIO bank: 10 uF plus one 100 nF capacitor per pin; use 22 uF for banks
  with heavy output loading.
- VCCAUX/AUXH: 120 ohm at 100 MHz ferrite filter, 10 uF, and one 100 nF per pin.
- VCCAUXA: its own 120 ohm ferrite filter, 10 uF, and 100 nF.
- Use X5R/X7R capacitors. Prefer 0201/0402 for 100 nF and 0603 for 10 uF.

The unused analog blocks are not connected like ordinary digital I/O:

- VSSADC, ADC_REFPx, ADC_DPx, and ADC_DNx go to ground; VCCADC18 is open.
- All VSSSDQ balls go to ground.
- SERDES RX, reference-clock, REFRET, and REXT inputs go to ground.
- SERDES TX outputs and SERDES power inputs remain open when both quads are
  unused, including VCCSDCK.

`pinout/u1-ball-map.csv` encodes these rules ball by ball.

## Bank plan

| Bank | Voltage | Primary use |
| --- | --- | --- |
| 0 | 3.3 V | QSPI boot, PMOD A, configuration status |
| 1 | 3.3 V | JTAG and SDRAM data/control |
| 2 | 3.3 V | SDRAM address/bank and PMOD B |
| 3 | 1.8 V | Reserved high-performance I/O |
| 4 | 1.8 V | Reserved high-performance I/O |
| 5 | 1.8 V | Reserved high-performance I/O |
| 6 | 3.3 V | LEDs, buttons, UART, microSD, PS/2 |
| 7 | 3.3 V | 25 MHz PLL clock input and HDMI/DVI pairs |

The exploratory AruviX signals are constrained in
`pinout/aruvix-certuspro-nx.pdc`. SDRAM and PMOD assignments are reservations
until their HDL ports exist.

## Configuration and debug

Rev A uses default x1 master-SPI boot at 3.3 V:

- `MCLK`: F15
- `MCSN`: F17
- `MOSI`: E18
- `MISO`: C21
- `PROGRAMN`: C20, 4.7 kohm pull-up to VCCIO0
- `INITN`: C19, 4.7 kohm pull-up to VCCIO0
- `DONE`: E15, 4.7 kohm pull-up to VCCIO0
- `MCSN`: 4.7 kohm pull-up to VCCIO0

The JTAG header and FT2232H channel A use H21/TCK, G19/TMS, H15/TDI,
J15/TDO, and F16/JTAG_EN. TDI, TMS, and TDO each need 4.7 kohm pull-ups;
TCK needs 2.2 kohm to ground; JTAG_EN needs 1 kohm to VCCIO1 for JTAG mode.

## PCB technology

This package invalidates the old four-layer ULX3S assumption. Lattice's
484-ball example uses:

- six copper layers,
- 0.10 mm trace/space,
- 0.40 mm escape-via pads with 0.254 mm drills,
- non-conductive epoxy-filled, planarized via-in-pad,
- multiple solid reference/power planes.

The board will use at least six layers; eight layers are preferred if the
fabricator's impedance and via-in-pad pricing remains within budget. The local
footprint uses Lattice's 19.0 mm body, 22x22 grid, 0.8 mm pitch, 0.45 mm copper
lands, and 0.40 mm solder-mask/paste openings. The assembler must approve this
land pattern and stackup before placement is frozen.

## Toolchain gate

Lattice Radiant supports LFCPNX on Windows 11 and supported x86-64 Linux
distributions, not macOS. The installed open-source `nextpnr-nexus` does not
list any LFCPNX device, so it cannot currently place, route, or produce a
bitstream for this part.

The Radiant free license treats LFCPNX as evaluation mode with a time-limited
bitstream. A subscription license is required before calling this a deployable
standalone board. Do not order assembled boards until all of these are true:

- [ ] Radiant is installed on a supported Windows/Linux x86-64 machine.
- [ ] A license appropriate for persistent LFCPNX bitstreams is confirmed.
- [ ] The AruviX Nexus top synthesizes, places, routes, and closes timing.
- [ ] Lattice Power Calculator results are committed and regulators are sized.
- [ ] The selected QSPI part appears in Radiant Programmer's supported list.
- [ ] The PCB fabricator approves the BBG484 via-in-pad stackup.

## Generated design assets

- `AruviX_CPNX.kicad_sym`: 11-unit, 484-ball FPGA symbol.
- `AruviX_CPNX.pretty/Lattice_BBG484_19x19mm_Layout22x22_P0.8mm.kicad_mod`:
  package footprint.
- `aruvix-certuspro-nx.kicad_sch`: native KiCad device-review cover sheet. Open
  `AruviX_CPNX.kicad_sym` in the Symbol Editor to inspect all 11 units and 484
  pins. This is not the subsystem schematic.
- `source/lfcpnx-100-bbg484-pins.csv`: normalized BBG484 subset of Lattice
  FPGA-SC-02022.
- `pinout/assignments.csv`: current and reserved board signals.
- `pinout/u1-ball-map.csv`: disposition of every FPGA ball.
- `pinout/aruvix-certuspro-nx.pdc`: exploratory RTL location and I/O constraints.
- `tools/generate_device.py`: deterministic generator and validator.

Regenerate after downloading the official pinout CSV:

```sh
python3 tools/generate_device.py --vendor-csv /path/to/FPGA-SC-02022.csv
```

Validate the committed normalized data without a vendor download:

```sh
python3 tools/generate_device.py --check
```

## Design review gates

- [x] Exact OPN and package captured.
- [x] All 484 balls uniquely represented in the source, symbol, footprint, and
  ball map.
- [x] Initial bank voltages and active AruviX I/O assignments checked.
- [x] Configuration pull network requirements recorded.
- [x] Unused ADC and SERDES ball treatment recorded.
- [ ] Power tree schematic and worst-case current budget reviewed.
- [ ] QSPI, JTAG/FTDI, SDRAM, HDMI, storage, keyboard, UI, and expansion sheets
  captured and ERC-clean.
- [ ] FPGA PDC checked against the placed-and-routed Radiant project.
- [ ] PCB placement, fanout, controlled impedance, return paths, and thermal
  behavior reviewed.
- [ ] DRC and independent ball-by-ball schematic/PCB/netlist audit complete.
- [ ] Gerbers, drills, stackup, assembly drawings, BOM, and position files
  reviewed before fabrication.

## License note

ULX3S is used as a functional and educational reference. This project does not
copy its PCB or silkscreen artwork. If ULX3S source files are copied into a
future derivative, its modified MIT hardware license and logo-preservation
condition must be followed.
