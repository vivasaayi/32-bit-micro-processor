# Rev-0.1 architecture and safety contract

## Release intent

This is a generic laboratory and hobby power module, not an FPGA-specific
power-sequencing design and not a certified USB product. Rev 0.1 is intended
for prototype assembly followed by electrical, thermal, interoperability, and
fault testing.

## PD input contract

The TPS25730AD ADC straps are selected as follows:

| Input | Decoded value | Meaning | Divider from LDO_3V3 |
| --- | ---: | --- | --- |
| ADCIN1 | 3 | minimum voltage 15 V | 162 kΩ / 38.3 kΩ |
| ADCIN2 | 4 | maximum 15 V; disable path on mismatch | 140 kΩ / 60.4 kΩ |
| ADCIN3 | 3 | operating current 3 A | 162 kΩ / 38.3 kΩ |
| ADCIN4 | 1 | maximum current 3 A | 191 kΩ / 9.53 kΩ |
| PD5VMAX | 0 | PD operation above 5 V | 10 kΩ to GND |

All divider values are 1% E96. Their worst-case ratios remain well inside the
data-sheet decode windows. A source that offers only 5 V, 9 V, 12 V, or less
than 3 A at 15 V produces a capability mismatch and the protected sink path
must remain disabled.

The controller is used in its standalone VBUS-powered configuration:
`VIN_3V3`, reserved pin 36, reserved pin 26 (through 10 kΩ), and `PD5VMAX`
(through 10 kΩ) are tied to GND. Four 10 nF local VBUS bypass capacitors, a
4.7 µF raw-port capacitor, and two 10 µF / 25 V X7R LDO capacitors follow TI's
pin-level application guidance. The protected bus uses one Panasonic
25SVPF47M 47 µF / 25 V polymer capacitor plus the eight 4.7 µF / 50 V X7R
converter input capacitors. The total is 84.6 µF nominal. Worst positive
tolerance is 47 x 1.20 + 8 x 4.7 x 1.10 = 97.76 µF, below the 100 µF
USB-PD/data-sheet maximum. At the negative polymer corner, the input MLCC bank
needs only 32.7% DC-bias retention after -10% tolerance and -15% temperature
to remain above 47 µF; exact vendor curves remain an AVL evidence gate.
`CAP_MIS` and `SINK_EN` each have a 47 kΩ pull-up to `LDO_3V3`; `FAULT_IN`
has the required 10 kΩ pull-up, and I2C uses 3.3 kΩ pull-ups.

Raw VBUS positive-surge protection is TI TVS2200DRVR (22 V standoff) rather
than a 16 V TVS that could avalanche during a legal 20 V VBUS fault. A Vishay
SS34-E3/57T is oriented from GND anode to VBUS cathode for negative disconnect
transients. CC1/CC2 use the controller's high-voltage protection and 330 pF
filters; a dedicated USB-C CC short-to-VBUS/IEC protector is an open
pre-compliance decision, and a generic 5.5 V shunt must not be substituted.

## Converter settings

TPSM63603 uses a 1.0 V feedback reference and a recommended 10 kΩ bottom
feedback resistor.

| Rail | RFB top | RFB bottom | RT | Nominal frequency | Minimum effective COUT |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.1 V | 1.00 kΩ | 10.0 kΩ | 33.2 kΩ | 400 kHz | 250 µF target |
| 1.8 V | 8.06 kΩ | 10.0 kΩ | 22.1 kΩ | 600 kHz | 120 µF |
| 3.3 V | 23.2 kΩ | 10.0 kΩ | 16.5 kΩ | 800 kHz | 40 µF |
| 5.0 V | 40.2 kΩ | 10.0 kΩ | 13.0 kΩ | 1 MHz | 25 µF |

The 1.1 V rail uses four GRM32ER60J107ME20L capacitors and the 1.8 V rail uses
two. The 3.3 V and 5 V rails each use two GRM32ER71A476ME15L capacitors. Exact
DC-bias and temperature curves remain a release gate; the 1.1 V and 1.8 V
banks require 91.9% and 88.2% bias retention respectively after applying
-20% tolerance and -15% temperature, so they are the tightest component
evidence and bench load-step/ripple gates.

The custom RDH0030A land pattern is based on TI's assembled BSR156A
TPSM63603 EVM rather than the vendor-hosted Ultra Librarian model. TI support
has acknowledged historical alignment errors in that Ultra Librarian model;
the generator therefore checks the measured EVM pad centers and clearances.

## Power budget

Maximum simultaneous output power is:

```text
1.1 V x 3 A + 1.8 V x 3 A + 3.3 V x 3 A + 5.0 V x 3 A = 33.6 W
```

Using conservative preliminary efficiencies of 75%, 80%, 85%, and 88%
respectively produces approximately 39.84 W at the protected 15 V bus, or
2.656 A before controller and interconnect losses. This is inside a 45 W
contract but leaves limited thermal and transient margin. Hardware testing at
all-rail full load is therefore a release gate, not an optional characterization.

The routed four-layer PCB is 115 mm x 95 mm. In1 is an unbroken ground plane;
the protected 15 V bus uses a 5 mm-wide In2 spine with paired branch vias, and
each TPSM63603 has four 0.25 mm thermal vias patterned after TI's assembled
EVM. A conservative 66.45 mm x 5 mm x 35 µm copper calculation is 6.55 mΩ,
17.4 mV, and 46.2 mW at 2.656 A. Fabrication must plug/fill and planarize the
module thermal vias from the component side.

## Safety invariants

1. The converter tree must remain unpowered unless a valid 15 V / 3 A explicit
   contract exists.
2. No output connector, copper neck, via field, or assembly option may reduce
   a 3 A path below its reviewed capacity.
3. Total capacitance behind the TPS25730AD sink path must stay within the USB
   PD/data-sheet inrush limit.
4. The USB connector shield is not silently treated as circuit ground; the
   bond network and enclosure decision remain explicit.
5. Rail outputs must not be externally driven above their nominal voltage.
   Pre-biased startup is supported, but reverse-energy behavior still requires
   bench validation.
6. Full-load tests use terminals and suitable wire, never solderless
   breadboards or Dupont jumpers.
7. USB-IF, EMC, safety, and environmental certification claims require
   evidence outside KiCad/ERC/DRC and simulation.

## Planned bench matrix

- At least three independent 45 W or higher PD adapters and both cable
  orientations.
- 5 V/9 V/12 V/insufficient-current source rejection.
- Individual and combined load steps from 10% to 100% load.
- Sixty-minute full-load thermal soak at room and worst intended ambient.
- Hard short and overload on each rail, including simultaneous faults.
- Hot-plug with zero load and maximum permitted pre-load.
- Output pre-bias and reverse-injection current measurement with USB absent.
- Startup/shutdown order, monotonicity, PG timing, and external EN control.
- Conducted ripple/noise with bandwidth-limited probing at each terminal.
