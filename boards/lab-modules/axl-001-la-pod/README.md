# AXL-001 — 8-channel logic analyzer pod PMOD module

Catalog #1 in the AruviX lab line (`../README.md`), level **L3** (instrument).
The FPGA becomes the test equipment: this pod feeds 8 buffered probe inputs
into a capture core students write themselves.

Status: **schematic generated, ERC clean (0/0), netlist reviewed. PCB layout
not started. Not released.**

## What it teaches

Trigger FSMs, BRAM ring buffers, run-length encoding, and a real host
protocol: the companion `la_capture` core captures to BRAM and `sump_uart`
speaks the sigrok/SUMP protocol so **PulseView connects directly** over the
UART. After this lab the pod is the platform's debug workhorse forever.

## Design

- **SN74LVC245APW** buffer at VCC = 3.3 V. LVC inputs are 5 V-tolerant at
  3.3 V supply — the deciding factor (per the line README review findings):
  the pod must survive probing 5 V DUTs.
- DIR hardwired low (B→A: probes enter the B port, PMOD leaves the A port),
  ~OE hardwired low (always enabled).
- Per channel: 100 kΩ pull-down (defined idle level for floating probes) →
  1 kΩ series (fault-current limit from hot/miswired DUTs) → buffer →
  100 Ω series → PMOD (module-driven line rule).
- Probe header J2: 2x05 vertical pin header, pins 1–8 = CH0–CH7 tips,
  pins 9/10 = probe grounds. MPN TBD (shrouded preferred for keyed pods).

| PMOD pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Net | CH0 | CH1 | CH2 | CH3 | GND | 3V3 | CH4 | CH5 | CH6 | CH7 | GND | 3V3 |

## Regenerate

```sh
python3 generate_design.py
```

## Remaining for release

- [ ] PCB layout, DRC, fab outputs
- [ ] `hdl/`: `la_capture` + `sump_uart` instantiation, testbench, ECP5 demo
- [ ] Pin the probe-header MPN; ship PulseView config + prebuilt bitstream
- [ ] BOM export and availability check, design-review checklist
