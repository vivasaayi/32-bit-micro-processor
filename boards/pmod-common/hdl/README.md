# AruviX shared HDL core library

The reusable Verilog cores that every PMOD module line's "HDL deliverable"
builds on. All cores pass a double gate before merge — run it any time:

```sh
./run_tests.sh   # iverilog self-checking sim + yosys synth_ecp5, per core
```

Current status: **28/28 checks green** (14 cores × sim + synth).

## Conventions

Verilog-2005, one file per core, no vendor primitives. Single `clk` +
synchronous active-low `rst_n`. Async external inputs pass a 2-FF
synchronizer inside the core (exceptions documented in headers — e.g.
`spi_master.miso` is source-synchronous by design). Bidirectional pins are
split `_i` / `_o` / `_oe` so the top level owns the tristate. Timing comes
from parameters (`CLK_HZ` default 25_000_000). Testbenches are
self-checking: golden-model or behavioral-peer comparison, error counters,
`$fatal` on failure, watchdogs, and a final `PASS` line the harness greps.

## Cores

| Core | For | Notes |
| --- | --- | --- |
| `debounce` | axs-001, human input | counter-settled level + rise/fall pulses |
| `edge_detect` | everywhere | rise/fall/toggle pulses (pre-synced input) |
| `pulse_timer` | axs-021 ultrasonic | trigger pulse + echo width in ticks, timeout |
| `quad_decoder` | axa-003, axs-005 | 4× count, glitch filter, invalid-step reject |
| `pwm_gen` | axa-001, LEDs | glitch-free duty/period latch at period start |
| `servo_pwm` | axa-005 | 50 Hz, 1–2 ms from 8-bit position (see header re code 128) |
| `seg7_scan` | axo-002 | N-digit mux, hex decode, inter-digit blanking |
| `ws2812_tx` | axa-009 | byte-stream GRB, skid buffer, auto frame latch |
| `uart_tx` / `uart_rx` | axs-046/024/025/044, axc-003/007 | 8N1, fractional baud; rx tolerates ±2%, flags frame errors |
| `spi_master` | all SPI modules | modes 0–3, gapless back-to-back bytes; caller owns cs_n |
| `i2c_master` | all I2C modules | command-driven, clock stretching, repeated START |
| `onewire_master` | axs-006 | Maxim standard speed; reset/presence, bit+byte ops |
| `i2s_rx` | axs-028/029 | generates SCK/WS (Type 7), 24-bit L/R capture |

Planned next (per line READMEs): `pdm_cic` (axs-027), `pid_core`,
`step_profile`, `deadtime_gen` (actuator), `vga_timing` + `chargen`,
`ps2_rx`, `sd_spi` (io line), `la_capture` + `sump_uart` (lab line).

## Adding a core

Drop `<name>.v` and `tb_<name>.v` here; the harness discovers them by
naming convention. A core is mergeable only when `./run_tests.sh` is fully
green and the header carries the purpose/consumers/parameter/port table.
