# Custom AruviX board — design plan

A first-ever PCB-design project and end-to-end learning platform: run the full
AruviX vertical (AruviCompiler → AruviAsm → AruviCore → AruviOS) on a
self-designed FPGA board. Budget ~$3000 (expect to spend ~half).

## Locked decisions

- **Chip:** Lattice ECP5-5G `LFE5UM5G-85F-8BG554I`, CABGA554. This keeps the
  open-source, macOS-native flow (yosys / nextpnr-ecp5 / ecppack /
  openFPGALoader), provides the largest ECP5 density, and exposes the 5 Gb/s
  DCUs. The dedicated `make -C fpga board-reva` target selects this exact
  device, package, and speed grade.
- **Approach:** **fork the ULX3S** (open hardware, KiCad sources on
  radiona/ULX3S). Start from a known-good schematic; keep the power / config /
  FT2232H blocks close to the proven design for rev-A.
- **De-risk first:** buy a real ULX3S 85F (~$155) now and prove the entire stack
  on known-good hardware *before* committing to a PCB spin. The custom board then
  just relocates a validated design to your own silicon.

## End-to-end gap (RTL / OS, not just PCB)

The SoC today has RAM + GPIO + UART **TX**. To be a real interactive platform:

| # | Piece | Status | Why |
|---|-------|--------|-----|
| 1 | UART **RX** | **DONE** (`AruviCore/io/uart_rx.v`) | type at the board, not just print |
| 2 | Timer + interrupts | **DONE** (`AruviCore/io/mtimer.v` + core trap path) | OS tick/preemption; `interrupt_req` now driven |
| 3 | AruviOS HAL | **DONE** (`aruvix-soc` feature) | OS boots on the SoC over the real UART, no QEMU |
| 4 | SPI (SD + config flash) | **DONE** (`spi_master.v` + `spi.rs`/`sd.rs`) | AruviOS boots off SPI flash AND brings up an SD card (SPI mode) |
| 5 | HDMI/DVI framebuffer | **DONE** (`text_vram.v` + `video.rs`) | AruviOS draws text to the screen over MMIO; needs only a board-top PLL for real HDMI |
| 6 | Keyboard (PS/2) | **DONE** (`ps2_kbd.v` + `kbd.rs`) | AruviOS reads a PS/2 keyboard; `term` = standalone computer (kbd in, HDMI out) |

### Timer + interrupt notes (done)

- `mtimer.v`: RISC-V `mtime`/`mtimecmp` (64-bit), level `irq` when `mtime >= mtimecmp`;
  cleared by writing a larger `mtimecmp`.
- Core (`cpu_core.v`) now takes traps at the FETCH boundary when `mstatus.MIE` is set
  and any `interrupt_req` line is high: saves `mepc`, sets `mcause` (interrupt bit +
  cause 7 for machine timer), does `MPIE<=MIE; MIE<=0`, vectors to `mtvec`.
- **MRET fixed**: restores `MIE<=MPIE; MPIE<=1` and is now guarded against the
  WRITEBACK `+4` so it resumes exactly at `mepc` (was a latent bug).
- **Added immediate CSR ops** `csrrwi/csrrsi/csrrci` (funct3 5/6/7) — previously
  unimplemented, so `csrsi mstatus, 8` silently did nothing.
- Firmware build now uses `-march=rv32im_zicsr` (CSR instructions).
- **Interrupt-driven I/O wired**: `uart_rx_valid` (level, cleared by reading RX) is
  routed to `interrupt_req[1]` (mcause 11), timer to `interrupt_req[0]` (mcause 7).
  `fpga/irq_echo.s` is a single mcause-dispatch handler with a timer heartbeat ISR +
  a UART-RX echo ISR; main loop only spins. This is the ISR skeleton for the HAL.
  Verified by `fpga/tb_aruvix_irq.v` (IRQ-ECHO PASS: 4 timer ticks + "Hi" echoed).

### AruviOS HAL notes (done)

AruviOS (`AruviOS/kernel-rv32/`, Rust `no_std`) now has a third platform next to
`qemu-virt` / `aruvix-hw`: the **`aruvix-soc`** feature, matching the *real* SoC
we built in RTL (not the older `uart.v`).

- `src/main.rs` — `platform` module for `aruvix-soc`: `UART_BASE 0x10000000`,
  `GPIO_BASE 0x10001000`, `TIMER_BASE 0x10002000`.
- `src/uart.rs` — SoC UART driver: `putc` polls TX busy (bit 0) at `+0`; `getc`
  does a single read of `+4` and tests `valid` (bit 8) — the read itself consumes
  the byte (the SoC uses the read strobe as `rd_ack`). `init()` is a no-op.
- `src/linker-soc.ld` — links low: 96 KB RAM `[0x8000, 0x20000)`, entry `0x8000`,
  16 KB stack. `build.rs` selects it when `CARGO_FEATURE_ARUVIX_SOC` is set.
- Build: `AruviOS/kernel-rv32/build_soc.sh` → `fpga/aruvios.hex` (same `@2000`
  `$readmemh` format as `gen_firmware.sh`). Kernel is ~37 KB + ~40 KB BSS; the
  BSS zero-loop is the bulk of boot time on the /8 core clock (~3.125 MHz).
- **Verified** by `fpga/tb_aruvios_soc.v` (`ARUVIOS-SOC PASS`): the kernel boots,
  prints its banner + `Platform: AruviX SoC (ECP5)` + `$ ` prompt on real TX, we
  type `echo ZZ<CR>` into real RX, the shell echoes the line, dispatches the
  command (`ZZ` printed again) and returns to the prompt — full RX→shell→TX loop.
- Testbench gotcha: iverilog does **not** treat `"\r"` as an escape (only
  `\n \t \\ \" \ddd`), so send CR as `8'h0d`, not `"\r"` (else it sends `'r'`).

### User programs on the SoC (done)

Compiled C programs (nqueens/sort/tree) now run as **processes** on the SoC via
`ecall` syscalls — the full AruviCompiler → OS → syscall → silicon loop.

- **Core RTL: added synchronous `ecall` trapping** (`cpu_core.v`). It previously
  handled only CSR ops / EBREAK / MRET; `ecall` (funct3=0, imm12=0) fell through
  as a no-op, so syscalls silently did nothing. Now `ecall` sets `mepc` = its own
  address, `mcause = 11` (**interrupt bit clear** — the OS handler compares
  `mcause == 11` exactly), does `MPIE<=MIE; MIE<=0`, and vectors to `mtvec`;
  the WRITEBACK `+4` is suppressed (like MRET). Not gated on MIE — exceptions are
  never masked. Verified against `trap.S` (saves regs on the user stack, calls
  `ksyscall`, advances `mepc+=4`, `mret`s back).
- **Relocation**: programs are absolute-linked (medlow), so link addr must equal
  load addr. `proc.rs` `USER_LOAD_ADDR` is now `0x1000` for `aruvix-soc` (the
  32 KB below the kernel) via `#[cfg]`; `user-soc.ld` links there;
  `build_user_progs_soc.sh` builds `src/progs/soc/*.bin`; `shell.rs` `cfg`-selects
  the blob set. SoC RAM layout: `0x1000` program, `0x4000` heap, `0x8000` kernel.
- **Heap**: AruviCompiler gained `--heap-base <addr>` (default unchanged:
  `0x80180000` OS / `0x10000` bare-metal). The SoC build passes `--heap-base
  0x4000` so `malloc` lands in RAM instead of off-map QEMU addresses.
- **Verified** by `fpga/tb_aruvios_prog.v` (`ARUVIOS-PROG PASS`): typing `sort`
  runs the program, which prints the correctly sorted `1 2 3 5 5 6 8 9` (ecall
  putchar/putint) and exits to the shell (syscall 93). `tree` likewise prints its
  BST in-order `1..9` from heap-allocated nodes. Full regression suite still green
  (echo, self-test, timer 5×, irq-echo, RX unit, AruviOS boot).

### SPI notes (RTL done)

- **`AruviCore/io/spi_master.v`**: mode-0 (CPOL=0/CPHA=0), MSB-first, one byte per
  transfer. Two regs at `0x10003000`: CTRL/STATUS (write bit0 = assert CS / drive
  `cs_n` low; read bit0 = busy) and DATA at `+4` (write a byte → 8-bit transfer;
  read → the byte shifted in). SCLK = core_clk/(2·SCLK_DIV), SCLK_DIV=4.
- **`fpga/spi_flash_model.v`** (sim only): behavioral 25-series NOR flash —
  `0x9F` JEDEC ID (EF 40 18) and `0x03` READ (3 addr bytes then streams). Contents
  from `INIT_FILE` ($readmemh) so a testbench can preload a boot image.
- **Verified** by `fpga/tb_aruvix_spi.v` (`SPI PASS`): firmware `fpga/spi_read.s`
  drives the master to read the JEDEC ID then 4 bytes (`"SPI!"`) from flash offset
  0, echoing all 7 on the UART. Synthesizes clean (yosys 0 problems, +~negligible
  LUTs); all prior regressions still pass with the new SoC port added.
- Testbench gotcha: `expect` is a reserved SystemVerilog keyword under `-g2012`;
  and give the last UART byte >1 byte-time (~87 µs @115200) to drain after `ebreak`
  before checking, since the CPU halts while it's still shifting out.
### Boot-from-storage (OS layer, done)

- **`AruviOS/kernel-rv32/src/spi.rs`**: `cs()`, `xfer()`, `flash_read(addr,buf)`,
  `flash_read_u32()`, `jedec_id()`. cfg-gated to `aruvix-soc`; `SPI_BASE` in the
  platform module. Shell gains `spiid` (print JEDEC ID) and `boot`/`flashrun`.
- **`boot`** reads a 4-byte LE length header at flash offset 0, then that many
  bytes (the SoC-linked program image) from offset 4 straight into `USER_LOAD_ADDR`
  (0x1000), and enters it via new `proc::run_at()` (no baked-in blob, no copy).
- **Verified** by `fpga/tb_aruvios_flash.v` (`ARUVIOS-FLASH PASS`): flash preloaded
  with `fpga/flash_sort.hex` (header + `src/progs/soc/sort.bin`); typing `boot`
  prints `[boot] loading 1920 bytes from SPI flash...`, runs the program (correct
  `1 2 3 5 5 6 8 9` via ecall), and returns to the shell. QEMU build unaffected
  (SPI is `#[cfg]`-gated out); all other regressions still pass.
- Make the flash image: `python3` header(len) + `src/progs/soc/sort.bin` →
  `fpga/flash_sort.hex` (one hex byte/line for the model's `$readmemh`).
### SD card (SPI mode, done)

- **`AruviOS/kernel-rv32/src/sd.rs`**: `init()` runs the SPI-mode handshake
  (80 idle clocks → CMD0 → CMD8 → ACMD41 loop → CMD58/OCR) and returns the
  addressing mode (SDHC block vs SDSC byte); `read_block(lba, buf)` does CMD17
  (R1 → wait token 0xFE → 512 bytes → CRC). Layered on `spi.rs`. Shell adds
  `sdinit` and `sdread <lba>`.
- **`fpga/spi_sd_model.v`** (sim only): behavioral SD card answering CMD0/8/55/41/
  58/17; block data from `INIT_FILE`, SDHC block addressing.
- **Verified** by `fpga/tb_aruvios_sd.v` (`ARUVIOS-SD PASS`): `sdinit` reports
  `SDHC/SDXC`, `sdread 0` returns the exact preloaded block (`"AruviX SD blk 0!"`).

### ⚠️ 128 KB RAM stack-overflow trap (fixed)

Adding `sd.rs` grew the kernel until `_stack_top` (`.bss` end + 16 KB stack)
crossed **0x20000**, putting the initial SP ~1 KB *outside* physical RAM. Early
stack frames were silently corrupted, so the shell echoed input but appeared to
**ignore every command** (dispatch ran on a trashed stack). A bare `. += 16K` in
the linker is NOT bounds-checked, so nothing flagged it. Fix: stack trimmed to
12 KB **and** an `ASSERT(_stack_top <= 0x20000, ...)` added to `linker-soc.ld` so
any future overflow fails the build loudly (verified: a 64 KB stack now errors
"image overflows the 128 KB RAM"). Lesson: on the real board, watch total RAM —
kernel `.text` + `.rodata` + `.data` + `.bss` + both stacks must fit 128 KB.

- **Next**: a persistent filesystem on the SD card (replace the RAM disk), and/or
  boot AruviOS itself from the card. Then move to physical ULX3S bring-up.

### HDMI/DVI video (building blocks done in sim)

HDMI on the ECP5 is DVI (TMDS). The pipeline is: pixel source → per-channel TMDS
encode (8→10 bit) → 10:1 serialize at 10× pixel clock → differential output. The
first two stages are plain RTL and **fully sim-verified**; the serializer + PLL
are ECP5 hard blocks (`ODDRX1F`/`EHXPLLL`) that plain iverilog can't run, so those
are synth/hardware-only.

- **`AruviCore/io/tmds_encoder.v`**: DVI 8b/10b encoder (transition-min XOR/XNOR +
  DC-balance running disparity; 4 control tokens during blanking). Verified by
  `fpga/tb_tmds.v` (`TMDS PASS`): all 256 bytes round-trip through encode→decode,
  4 control tokens correct, running disparity bounded ≤8. Synth: 125 LUT4, 0 probs.
- **`AruviCore/io/video_timing.v`**: VESA 640x480@60 raster (hpos/vpos/de/hsync/
  vsync/frame_start; 800×525 total). Verified by `fpga/tb_video_timing.v`
  (`VIDEO-TIMING PASS`): 420000 px/frame, 307200 active, hsync 96px@656, 1 vsync
  pulse. Synth: 54 LUT4, 0 probs. Sync is active-high here; VESA 640x480 is
  negative — the integrator inverts.
- **`AruviCore/io/text_video.v`**: text-mode pixel source — an 80×60 char buffer
  + 8×8 font ROM → RGB. (A full 640×480 bitmap is ~300 KB, too big for the 128 KB
  RAM; 4.8 KB text + 2 KB font is the compact alternative.) Buffer/font load from
  hex (`fpga/textbuf.hex`, `fpga/fontrom.hex`, generated by a Python script).
  Verified by `fpga/tb_text_video.v` (`TEXT-VIDEO PASS`): renders the top-left as
  ASCII art (visibly spells `ARUVIOS` / `HDMI 640X480`) with **0** per-pixel
  mismatches vs an independent font lookup. Lookups are combinational for now;
  hardware at higher pixel clocks should register them + delay de/sync to match.
- **`fpga/hdmi_out.v`** (synth/HW only): the 10:1 DDR gearbox — each channel's
  10-bit symbol shifted out 2 bits/`clk_5x` cycle via ECP5 `ODDRX1F`; 4th channel
  is the TMDS bit clock; differential dp/dn per gpdi pair. Can't run in iverilog.
- **`fpga/dvi_top.v`**: text_video → 3× tmds_encoder (hsync/vsync control on the
  blue channel, VESA-negative) → hdmi_out → gpdi. **Whole chain synthesizes for
  ECP5**: 0 problems, 371 LUT4, 8 ODDRX1F, 86 FF.
### MMIO text VRAM — AruviOS draws to the screen (done)

- **`AruviCore/io/text_vram.v`**: a CPU-writable text buffer that drives the video
  pipeline. **True dual-clock**: the CPU writes glyph codes on `core_clk`
  (~3.125 MHz) while the video side reads on the pixel clock (`clk`, 25 MHz) — the
  buffer IS the clock-domain crossing (benign for text: at worst one frame shows
  the old/new glyph, no tearing at 60 Hz). Contains the timing + 8×8 font ROM.
- **SoC integration** (`aruvix_soc.v`): text VRAM at `0x10004000` (byte per cell,
  `row*80+col`), pixel clock = the top `clk` (25 MHz; core is `clk/8`). Raw video
  (`vid_de/hsync/vsync/red/green/blue`) exposed as SoC outputs for the board-top
  TMDS stage. New `FONT_FILE` param loads the font ROM.
- **AruviOS `src/video.rs`**: `clear()`, `putc_at()`, `puts_at()` over the 80×60
  grid; shell `screen [text]` command.
- **Verified**: `fpga/tb_aruvix_vram.v` (`VRAM PASS`, firmware writes "ARUVIX") and
  `fpga/tb_aruvios_screen.v` (`ARUVIOS-SCREEN PASS`: boot AruviOS, type
  `screen ARUVIX` over UART, sample the video output — the glyphs render with 0
  per-pixel mismatch). Full SoC **synthesizes for ECP5**: 0 problems, 10773 LUT4,
  64 DP16KD (fits the 45F's 108 EBR / ~44K LUT), 1600 FF. All prior regressions
  still pass.
- **Only remaining (hardware-only)**: a board top wrapping `aruvix_soc` + an
  `EHXPLLL` (clk_pix 25 MHz + clk_5x 125 MHz) + the 3× `tmds_encoder` + `hdmi_out`
  serializer → `gpdi` pins. All sim-verified except the ECP5 serializer/PLL, which
  need a real ULX3S + monitor to validate.

### Scrolling console + cursor (done)

- **Hardware scroll** (`text_vram.v`): a `scroll_row` register (MMIO `0x10007000`)
  offsets the video read — `phys_row = (row + scroll_row) mod ROWS`. Scrolling up
  is a single register write + clearing one line: no data movement, no shadow
  buffer (which wouldn't fit the tight RAM), no VRAM readback. Resets to 0.
- **`video.rs` console**: cursor (visible-coord `CUR_ROW`/`CUR_COL`) + `SCROLL`
  tracking; `cputc` handles printable/newline/backspace/wrap and scrolls at the
  bottom; the cursor is a solid block glyph (`0x7F`) drawn/erased each write.
  `clear()` also zeroes the scroll so direct `puts_at` stays aligned.
- Shell: `term` now uses the console (multi-line, wraps, scrolls, cursor; Esc
  exits, Enter = newline) and `lines [n]` prints numbered lines to demo scrolling.
- **Verified** by `fpga/tb_aruvios_scroll.v` (`SCROLL PASS`): `lines 70` on a
  60-row screen scrolls so the top visible row decodes to line **11** and line
  **69** lands on row 58 (lines 00–10 scrolled off) — checked by font-decoding the
  sampled video. `term` still renders typed text (`ARUVIOS-TERM PASS`).

### PS/2 keyboard — a standalone computer (done)

- **`AruviCore/io/ps2_kbd.v`**: PS/2 receiver — 2-FF-syncs the async clk/data,
  shifts an 11-bit frame (start, 8 data LSB-first, odd parity, stop), checks
  framing, presents the raw scan code with `valid`/`rd_ack` (same contract as
  uart_rx). Verified by `fpga/tb_ps2_kbd.v` (`PS2 PASS`). MMIO at `0x10006000`.
- **`AruviOS/kernel-rv32/src/kbd.rs`**: the set-2 state machine (`0xF0` release /
  `0xE0` extended prefixes, shift modifier) + scancode→ASCII (uppercase, matching
  the uppercase-only font). Shell `term` = a standalone terminal: PS/2 keyboard in,
  HDMI text screen out, mirror to serial, Enter exits.
- **Verified**: `fpga/tb_aruvix_kbd.v` (`KBD-SOC PASS`, firmware echoes scancodes
  `33 43 5A`) and `fpga/tb_aruvios_term.v` (`ARUVIOS-TERM PASS`: boot AruviOS, type
  `term`, drive PS/2 H/I/Enter → "HI" renders on the video output, 0 mismatch).
  Full SoC synthesizes for ECP5: 0 problems, 11841 LUT4, 64 DP16KD (fits 45F).
- **Test-pacing gotcha**: the keyboard holding register is one byte (drops on
  overrun, like a real slow-typing model). A testbench must space PS/2 frames
  wider than the consumer's per-key cost (UART echo blocks ~87 µs) AND wait for
  the `term` banner *after* its ~40 ms VRAM clear before typing — else keystrokes
  are lost to the clear. Not an RTL issue; real typing is ~100 ms/key.

## Memory map (current)

```
0x00000000..0x0001FFFF  128 KB block RAM (code+data+stack); entry 0x8000
0x10000000              UART TX   store byte -> serial out; load -> {31'b0, busy}
0x10000004              UART RX    load -> {23'b0, valid, byte}; the read consumes it
0x10001000              GPIO       store -> LED register; load -> readback
0x10002000..0x1000200C  mtimer     mtime[lo,hi], mtimecmp[lo,hi] -> core IRQ 0
0x10003000/4            SPI        CTRL/STATUS (CS/busy), DATA (byte xfer) -> NOR flash / SD
0x10004000..0x100052BF  Text VRAM  byte per cell (row*80+col) -> HDMI/DVI text video
0x10006000              PS/2 kbd   load -> {23'b0, valid, scancode}; the read consumes it
0x10007000              Scroll     store -> text-video hardware-scroll row (displayed top line)
```

RX software protocol: poll `0x10000004`; if bit 8 (`valid`) is set, bits [7:0]
are the received byte and the read itself clears `valid`.

## rev-A hardware spec

- **FPGA:** `LFE5UM5G-85F-8BG554I`, CABGA554.
- **Clock:** 25 MHz oscillator → matches `CLK_HZ=25_000_000` (zero RTL change);
  on-chip PLL for video later.
- **Power:** the active `LFE5UM5G-85F-8BG554I` target requires a 1.2 V core,
  2.5 V auxiliary, and 3.3 V I/O. Do not copy the ULX3S 1.1 V core setting.
  See `boards/aruvix-ecp5/power-plan.md` for the active rev-A baseline.
- **Config:** SPI NOR flash (e.g. IS25LP128) for standalone boot.
- **Programming/UART:** FT2232H (JTAG + USB-serial) so `openFPGALoader` and the
  UART "just work."
- **On-board I/O:** 8 LEDs, reset button, DIP switches.
- **Peripherals:** microSD (SPI), HDMI connector, 2× PMOD (expansion escape
  hatch), USB-HID / PS/2 header, and one optional SFP+ cage on DCU0 channel 0.
- **Board:** 6-layer impedance-controlled PCB. Finalize the stack and 100 Ohm
  differential geometries with the fabricator before routing TMDS or SERDES.

## Budget (~$3000)

| Item | ~Cost |
|------|------|
| Real ULX3S 85F (dev + reference) | $155 |
| Bench tools (multimeter, logic analyzer, scope, hot-air, iron, magnifier) | $400–600 |
| Rev-A: 6-layer impedance-controlled BGA assembly, ~5 boards + parts | $700–1200 |
| Rev-B spin (plan for one) | $700–1200 |
| Spares, connectors, microSD, cables | $150 |
| Contingency / rev-C | remainder |

## Roadmap

1. **Prove the stack on real ULX3S:** blink → `soc_selftest` → **UART RX (done)**
   → **timer/interrupts (done)** → **AruviOS HAL (done in sim)**. AruviOS now
   boots and takes typed input over serial on the synthesizable SoC — *the real
   milestone, reached in iverilog; next is running it on a physical ULX3S.*
2. **Learn KiCad on the ULX3S sources** — subsystem by subsystem (power, config,
   FTDI, clock). This is the tutorial.
3. **Design rev-A** — fork it; your peripherals/form factor, proven scary blocks.
   DRC + a schematic/pin review cross-checked against a new `.lpf`.
4. **Fab rev-A assembled;** bring up bottom-up: power rails → config → blink →
   selftest → UART → SD → rest.
5. **Land in repo:** add `board/aruvix_r1/` with its `.lpf`; do the
   board-abstraction refactor (`make BOARD=…`) so ULX3S and the custom board
   coexist.

## Testing the RTL

```sh
RTL="AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v \
     AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v AruviCore/io/mtimer.v \
     AruviCore/io/spi_master.v"

# UART RX unit test
iverilog -g2012 -o rx.vvp fpga/tb_uart_rx.v AruviCore/io/uart_rx.v && vvp rx.vvp

# End-to-end echo (RX -> CPU -> TX)
./fpga/gen_firmware.sh fpga/echo.s fpga/echo.hex
iverilog -g2012 -o echo.vvp fpga/tb_aruvix_echo.v fpga/aruvix_soc.v $RTL && vvp echo.vvp

# Timer interrupt demo (mtimecmp/mstatus.MIE -> ISR -> MRET)
./fpga/gen_firmware.sh fpga/timer_irq.s fpga/timer_irq.hex
iverilog -g2012 -o soc.vvp fpga/tb_aruvix_soc.v fpga/aruvix_soc.v $RTL
vvp soc.vvp +hexfile=fpga/timer_irq.hex   # expect 5 TRAP/MRET, LED=0x05

# Self-test regression (LED=0xA5, UART "OK")
./fpga/gen_firmware.sh fpga/soc_selftest.s fpga/soc_selftest.hex
vvp soc.vvp +hexfile=fpga/soc_selftest.hex

# AruviOS boots on the SoC over real UART, echoes a typed command
( cd AruviOS/kernel-rv32 && ./build_user_progs_soc.sh && ./build_soc.sh )
iverilog -g2012 -o os.vvp fpga/tb_aruvios_soc.v fpga/aruvix_soc.v $RTL
vvp os.vvp                                           # expect ARUVIOS-SOC PASS

# AruviOS runs a compiled C program as a process via ecall syscalls
iverilog -g2012 -o prog.vvp fpga/tb_aruvios_prog.v fpga/aruvix_soc.v $RTL
vvp prog.vvp                                          # expect ARUVIOS-PROG PASS

# SPI master reads a NOR flash (JEDEC ID + data bytes)
./fpga/gen_firmware.sh fpga/spi_read.s fpga/spi_read.hex
iverilog -g2012 -o spi.vvp fpga/tb_aruvix_spi.v fpga/aruvix_soc.v \
     fpga/spi_flash_model.v $RTL AruviCore/io/spi_master.v
vvp spi.vvp                                           # expect SPI PASS

# AruviOS boots a program off SPI flash (boot-from-storage)
python3 -c "import sys;p=open('AruviOS/kernel-rv32/src/progs/soc/sort.bin','rb').read();\
open('fpga/flash_sort.hex','w').write(''.join('%02x\n'%b for b in len(p).to_bytes(4,'little')+p))"
iverilog -g2012 -o flash.vvp fpga/tb_aruvios_flash.v fpga/aruvix_soc.v \
     fpga/spi_flash_model.v $RTL
vvp flash.vvp                                         # expect ARUVIOS-FLASH PASS

# AruviOS brings up an SD card (SPI mode) and reads a block
python3 -c "open('fpga/sd_block.hex','w').write(''.join('%02x\n'%b for b in b'AruviX SD blk 0!'))"
iverilog -g2012 -o sd.vvp fpga/tb_aruvios_sd.v fpga/aruvix_soc.v \
     fpga/spi_sd_model.v $RTL
vvp sd.vvp                                            # expect ARUVIOS-SD PASS

# DVI/HDMI building blocks (unit tests, no SoC needed)
iverilog -g2012 -o tmds.vvp fpga/tb_tmds.v AruviCore/io/tmds_encoder.v && vvp tmds.vvp
iverilog -g2012 -o vt.vvp fpga/tb_video_timing.v AruviCore/io/video_timing.v && vvp vt.vvp
iverilog -g2012 -o txv.vvp fpga/tb_text_video.v \
     AruviCore/io/text_video.v AruviCore/io/video_timing.v && vvp txv.vvp
#   expect TMDS PASS, VIDEO-TIMING PASS, TEXT-VIDEO PASS (renders "ARUVIOS")

# Full DVI top synth-check (serializer is ECP5-only, not sim-able)
cd fpga && yosys -p "read_verilog -sv ../AruviCore/io/video_timing.v \
     ../AruviCore/io/tmds_encoder.v ../AruviCore/io/text_video.v hdmi_out.v \
     dvi_top.v; synth_ecp5 -top dvi_top"   # expect 0 problems, 8 ODDRX1F

# AruviOS draws text to the HDMI screen over MMIO VRAM
iverilog -g2012 -o scr.vvp fpga/tb_aruvios_screen.v fpga/aruvix_soc.v $RTL \
     AruviCore/io/video_timing.v AruviCore/io/text_vram.v
vvp scr.vvp                                           # expect ARUVIOS-SCREEN PASS

# PS/2 keyboard: unit, SoC firmware, and standalone-terminal (kbd -> HDMI) tests
iverilog -g2012 -o ps2.vvp fpga/tb_ps2_kbd.v AruviCore/io/ps2_kbd.v && vvp ps2.vvp
VID="AruviCore/io/video_timing.v AruviCore/io/text_vram.v AruviCore/io/ps2_kbd.v"
./fpga/gen_firmware.sh fpga/kbd_test.s fpga/kbd_test.hex
iverilog -g2012 -o kbd.vvp fpga/tb_aruvix_kbd.v fpga/aruvix_soc.v $RTL $VID && vvp kbd.vvp
iverilog -g2012 -o term.vvp fpga/tb_aruvios_term.v fpga/aruvix_soc.v $RTL $VID && vvp term.vvp
#   expect PS2 PASS, KBD-SOC PASS, ARUVIOS-TERM PASS

# ECP5 synth-check (fabric fit)
cd fpga && make DEVICE=45k
```
