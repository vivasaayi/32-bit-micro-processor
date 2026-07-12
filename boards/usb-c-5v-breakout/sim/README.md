# USB-C 5 V breakout simulation harness

This folder contains standalone SPICE simulations for the USB-C 5 V breakout
power path. These simulations are intentionally separate from the production
KiCad schematic because the IC behavior is approximated.

## Scope

The current harness simulates:

- USB-C 5 V source hot-plug through approximate cable resistance/inductance;
- input capacitance and a simple positive TVS clamp approximation;
- a behavioral eFuse with finite on-resistance, current limiting, dV/dt ramp,
  and reverse-current blocking approximation;
- output capacitance;
- 3 A load, load-step, short-circuit, and reverse-backfeed scenarios.

It does not accurately model:

- the internal TPS259470A fault timer, thermal shutdown, or exact analog
  thresholds;
- the TUSB320LAI Type-C state machine;
- PCB thermal behavior;
- connector heating;
- USB Power Delivery negotiation.

## Running

If a standalone `ngspice` executable is installed:

```sh
sh boards/usb-c-5v-breakout/sim/run_all.sh
```

If ngspice is installed elsewhere:

```sh
NGSPICE=/path/to/ngspice sh boards/usb-c-5v-breakout/sim/run_all.sh
```

Generated CSV, JSON, summary, and log files are written to `results/` and are
ignored by git. `run_all.sh` executes every scenario in ngspice and in the
independent Python state-space model. Release QA compares their key
steady-state, fault, and peak-stress measurements so a regression cannot
silently pass in only one implementation.

On macOS KiCad may bundle `libngspice` for the GUI simulator without shipping a
standalone `ngspice` command. In that case, use the Python runner:

```sh
python3 boards/usb-c-5v-breakout/sim/simulate_power_path.py
```

The Python runner uses the same simplified behavioral assumptions and writes
CSV files plus `results/summary.md`.

## Testbenches

- `testbenches/hotplug_3a_load.cir`: 5 V hot-plug, eFuse ramp, then 3 A load.
- `testbenches/load_step_0p1_to_3a.cir`: startup at 0.1 A, then step to 3 A.
- `testbenches/short_circuit.cir`: startup at light load, then 20 mOhm output
  short.
- `testbenches/reverse_backfeed.cir`: USB source off, 5 V backfed into the
  protected output.

`simulate_power_path.py` runs equivalent scenarios without requiring ngspice.

## Parameters to revisit

The most important placeholders are in each `.cir` file:

- `EFUSE_RON`: pass resistance used for conduction-loss estimation;
- `EFUSE_ILIM`: smooth current-limit target;
- `EFUSE_DELAY` and `EFUSE_RAMP`: startup dV/dt approximation;
- `RCABLE` and `LCABLE`: cable/source parasitics;
- `CIN`, `COUT`, `ESR_IN`, `ESR_OUT`: board capacitance and ESR estimates.

Before relying on the numbers, update these from the TPS259470A datasheet,
measured cable/source data, and the selected capacitor datasheets.
