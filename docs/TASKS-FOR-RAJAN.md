# Tasks for Rajan — AruviX custom board

> **Target update, 2026-07-10:** the active custom board is back on
> ECP5/ECP5-5G so rev-A can ship without a paid FPGA tool license. Start with
> `boards/aruvix-ecp5/README.md`, `docs/fpga/04-revA-hardware-design.md`, and
> `docs/hw/01-ulx3s-study-guide.md`. The CertusPro-NX/LFCPNX work is parked as
> future commercial-board research.

## Active ECP5 gates

- [x] Prove the standalone AruviX computer through Yosys, nextpnr-ecp5, and
      ecppack.
- [x] Keep ULX3S as the functional/electrical reference for the first board.
- [x] Exact OPN frozen: `LFE5UM5G-85F-8BG554I` (ECP5-5G, 85K,
      speed grade 8, industrial temperature, CABGA554).
- [x] Generate the CABGA554 symbol, footprint, 554-ball review map, provisional
      board assignments, and LPF; pass nextpnr timing on the exact target.
- [x] SERDES decision: route DCU0 channel 0 to one SFP+ cage, keep the normal
      computer independent of it, leave DCU0 channel 1 unused, and disable DCU1.
- [ ] Obtain Lattice clarification on the unused-DCU document conflict before
      fabrication sign-off.
- [ ] Purchase prototype FPGA inventory before PCB layout release.
- [x] Confirm and capture FT2232H + EEPROM for JTAG/UART.
- [ ] Confirm USB-C for power/data.
- [ ] Decide whether to build the FT2232H practice board before rev-A.
- [x] Capture and review the power, FPGA, configuration, FTDI, video,
      storage/keyboard, and UI/expansion schematic sheets.
- [ ] Freeze rev-A FPGA ball assignments and update `fpga/board_r1.lpf`.
- [ ] Re-run `make board` with the final rev-A LPF before PCB layout.

Active design directory: `boards/aruvix-ecp5/`.

Your running action list: the things **you** do (hands-on, decisions, purchases)
vs. what the agent/tools have already done. Check items off as you go. Updated
2026-07-05.

> Big picture: the software + RTL stack is **done and proven in sim**, and the
> full bitstream (`fpga/board_top.bit`) **closes timing and packs**. What's left
> is the hardware: learn KiCad on the ULX3S, build a cheap practice board, then
> design/fab/bring-up rev-A. Plans: `docs/fpga/04-revA-hardware-design.md` and
> `docs/hw/01-ulx3s-study-guide.md`.

---

## ✅ Done (agent + tools) — nothing for you here

- [x] SoC + AruviOS: UART, timer, IRQ/ecall, SPI flash boot, SD, HDMI text video
      (cursor + hardware scroll), PS/2 keyboard → `term` standalone computer.
      All 20+ testbenches PASS.
- [x] `fpga/board_top.v` + `pll_video.v` (EHXPLLL) + DVI serializer = complete
      standalone-computer bitstream, AruviOS + font baked into BRAM.
- [x] **Timing closed** on LFE5U-45F speed-6: clk_pix 50.9 MHz (need 25),
      clk_5x 285 MHz (need 125), core 5.3 MHz. `fpga/board_top.bit` packs (1.1 MB).
- [x] Legacy RTL moved to `AruviCore/legacy/`; `AruviCore/io/` = exact SoC parts.
- [x] oss-cad-suite installed (`~/tools/oss-cad-suite`); ULX3S sources cloned
      (`~/work/reference/ulx3s`); sheet-by-sheet study guide written.

---

## ▶ NOW — Phase 1: learn the ULX3S schematic (1–2 evenings/sheet)

- [ ] Install KiCad: `brew install --cask kicad`
- [ ] Open `~/work/reference/ulx3s/ulx3s.pro`; skim the top sheet.
- [ ] Work these sheets **in order**, following `docs/hw/01-ulx3s-study-guide.md`.
      For each: answer the guide's questions in writing → `docs/hw/notes-<sheet>.md`,
      then **redraw the block from scratch** (redraw, don't copy):
    - [ ] `power.sch` — the 3 bucks (TLV62569). *Start here.* Trace 5 V → each rail.
    - [ ] `usb.sch` — FT231X pattern + the US2 PS/2-keyboard trick + 25 MHz osc.
    - [ ] `flash.sch` — IS25LP128 on sysCONFIG; write the boot sequence in your words.
    - [ ] `gpdi.sch` — TMDS pairs + series R (ignore the PCA9306/DDC).
    - [ ] `wifi.sch` — extract **only** the microSD circuit (ignore ESP32).
    - [ ] `blinkey.sch` / `gpio.sch` — LED resistors, button/pullup pattern.
    - [ ] Skim only (no redraw): `ram.sch`, `analog.sch`, `serdes.sch`.
- [ ] After each sheet, ping the agent to review your notes/redraw & answers.

## ▶ Parallel — Phase 2: the $60 practice board (highly recommended)

A 2-layer FT2232H → JTAG+UART breakout. Teaches the whole fab flow cheaply and
becomes your rev-A JTAG/UART probe.
- [ ] Decide: do the practice board, or go straight to rev-A? (Recommend: do it.)
- [ ] If yes: design in KiCad (agent can spec the schematic), order from JLCPCB,
      bring up over USB. Target ~2 weeks, ~$60.

## ⏸ Xilinx / PYNQ-Z2 track — PARKED (waiting on a Windows Vivado machine)

Decision (2026-07-05): don't run Vivado on the Linux VPS; build on a dedicated
**Windows** machine instead. The RTL port is DONE and vendor-agnostic — nothing
to redo. The Linux box (`ssh vivado`) stays useful for the open-source flow
(all AruviX sims pass there).
- [ ] Buy / set up the Windows Vivado machine.
- [ ] Install Vivado ML Standard (free; supports xc7z020), open `fpga/xilinx/`.
- [ ] Resolve the ONE open question: the **PL clock source** on PYNQ-Z2 — external
      oscillator pin vs Zynq PS `FCLK_CLK0` (see `pynq_z2.xdc` note). Agent can
      finish this once we know.
- [ ] Build with `build_vivado.tcl` + `pynq_z2.xdc` → `aruvix_pynq.bit`, program board.
Ready & confirmed: SoC is vendor-neutral RTL; `pynq_z2.xdc` pins (LED/btn/PMOD)
from the official base.xdc; MMCM clock swap (`clkgen_25.v`) written; top
elaborates clean.

## ⏳ Decisions you own (agent will advise, you choose)

- [ ] **FT2232H vs FT231X** — plan says upgrade to FT2232H (real JTAG). Confirm.
- [ ] **USB-C vs micro-USB** for power+data (USB-C needs 2× 5.1k CC pulldowns).
- [ ] **Config-flash + microSD split** (recommended: no sharing/mux) — confirm.
- [ ] **Buy tools now?** (iron, hot-air, multimeter, USB microscope, cheap scope
      + logic analyzer ≈ $800). Needed by Phase 5; buy before then.
- [ ] Keep the soft-power transistor pair, or a plain slide switch? (decide in redraw)

## ⬜ Later phases (blocked on the above)

- [ ] Phase 3 — rev-A schematic (8 sheets per the study guide). Agent does the
      ball-by-ball pinout review against `board_top.v` ports + `board_r1.lpf`.
- [ ] Phase 4 — layout + DRC (BGA fanout, 100 Ω TMDS pairs, decoupling per rail).
- [ ] Phase 5 — fab (JLC, ~3 wk) + bottom-up bring-up:
      rails → FT2232H enumerates → `openFPGALoader --detect` (IDCODE) → blink →
      `soc_selftest` → AruviOS shell → SD/HDMI/keyboard → `term` on your board →
      flash W25Q128 → standalone boot, no PC.

---

## Reference

- Hardware plan + budget + risk register: `docs/fpga/04-revA-hardware-design.md`
- Sheet-by-sheet study guide: `docs/hw/01-ulx3s-study-guide.md`
- Build the bitstream: `cd fpga && PATH=$HOME/tools/oss-cad-suite/bin:$PATH make board`
- Flash a real ULX3S (if you get one for reference): `make board-flash`
- ULX3S sources: `~/work/reference/ulx3s` · toolchain: `~/tools/oss-cad-suite`
