# AruviX rev-A — custom board design plan & platform review

> **Active board direction, 2026-07-10:** rev-A uses ECP5/ECP5-5G so the board
> can be built and programmed with the open-source flow and no paid FPGA tool
> license. The CertusPro-NX/LFCPNX work is parked for a later commercial board.
> See `boards/aruvix-ecp5/README.md` for the current board-level decision.

Date: 2026-07-05. Status: software stack functionally complete in sim; starting
the hardware design phase. Budget ~$3000. First-ever PCB; the board is itself a
learning-platform deliverable ("learn end to end in one place").

Decision: **go straight to our own board.** We study the ULX3S design files
(open hardware, KiCad) as the reference schematic, but we do not gate progress
on buying/bringing-up someone else's board.

---

## 1. Where the platform stands (review)

### Software / RTL — proven in sim, synthesizes for ECP5-45F

| Layer | What works | Proof |
|---|---|---|
| AruviCompiler | C → RV32 asm, `-os` mode, `--heap-base` | 23-test crosscheck corpus |
| AruviAsm / GNU | both assemble the same sources | crosscheck green |
| AruviCore CPU | RV32IM multicycle, CSRs, traps (irq + ecall), MRET | timer/irq/ecall testbenches |
| SoC (`fpga/aruvix_soc.v`) | RAM 128 KB, UART TX/RX, GPIO, mtimer, SPI, text VRAM + scroll, PS/2 | 15+ testbenches, all PASS |
| AruviOS (`aruvix-soc`) | boots, shell, C processes via ecall, SPI flash boot, SD read, HDMI text console w/ cursor+scroll, PS/2 input | ARUVIOS-{SOC,PROG,FLASH,SD,SCREEN,TERM,SCROLL} PASS |
| DVI chain | TMDS encoder (round-trip proven), 640×480 timing, text pixel source, ODDRX1F serializer | TMDS/VIDEO-TIMING/TEXT-VIDEO PASS + synth 0 problems |
| Fabric fit | whole SoC: ~11.3K LUT4, 64/108 EBR, 1.6K FF | `synth_ecp5` clean |

**The `term` milestone**: PS/2 keyboard in → AruviOS console → HDMI text out.
The SoC is a standalone computer. That is exactly what rev-A must run.

### Phase-0 progress (updated 2026-07-10)

- ✅ `fpga/pll_video.v` — `EHXPLLL`, 25 MHz → 125 MHz (`clk_5x`) + 25 MHz (pixel).
- ✅ `fpga/board_top.v` — the complete standalone computer: `aruvix_soc` + PLL +
  3× TMDS + `hdmi_out`, AruviOS firmware & font baked into BRAM. Its port list
  is the RTL↔PCB contract. Synth: 0 problems, 1 EHXPLLL, 8 ODDRX1F, 64 DP16KD,
  ~13K LUT4.
- ✅ `fpga/board_r1.lpf` — the board pinout (ULX3S sites as placeholders, so the
  same bitstream also runs on a ULX3S for reference).
- ✅ `make board` / `make board-flash` targets (rebuilds AruviOS + synth + P&R +
  pack); P&R emits `board_top_timing.json`.
- ✅ Legacy RTL moved to `AruviCore/legacy/` — `AruviCore/io/` is now exactly
  the SoC parts list.
- ✅ oss-cad-suite installed (`~/tools/oss-cad-suite`, 2026-07-05 build) —
  nextpnr-ecp5, ecppack, openFPGALoader. Add to PATH:
  `export PATH="$HOME/tools/oss-cad-suite/bin:$PATH"`.
- ✅ **TIMING CLOSED** on the exact rev-A `LFE5UM5G-85F-8BG554I` target with
  `make board-reva`. Available versus required: TMDS shift 405.68 versus
  125 MHz, pixel 80.52 versus 25 MHz, and core 8.41 versus 3.2 MHz. The video
  pipeline fix and all video regressions remain in place.
- ✅ **`fpga/board_top_reva.bit` packs** for the complete standalone computer
  (AruviOS + font baked in) using the generated CABGA554 constraints.

**Phase 0 is COMPLETE.** The RTL↔PCB contract (`board_top.v` ports plus the
generated rev-A LPF) is frozen and proven through the full open-source flow.
Next: capture and review the rev-A schematic, while developing the optional
DCUA 1.25 Gb/s loopback proof independently of the standalone-computer path.

### Gaps that block a bitstream (software side, do BEFORE layout)

1. **No final board top.** `aruvix_soc` emits raw video; `dvi_top` is a
   standalone demo with its *own* pixel source. Nothing yet instantiates
   `aruvix_soc` + PLL + 3× `tmds_encoder` + `hdmi_out` as one synthesizable
   top. This file defines the board's pinout — write it first.
2. **No `EHXPLLL` instance.** Need 25 MHz in → 125 MHz (`clk_5x`) + pass-through
   25 MHz pixel clock. Synth/HW-only, ~20 lines.
3. **Pinout freeze.** `ulx3s.lpf` is reference only. The custom board gets its
   own `.lpf` derived from the schematic; the board top's port list is the
   contract between RTL and PCB.
4. **Timing closure at 125 MHz** for the serializer domain — must pass nextpnr
   (not just yosys). Install `nextpnr-ecp5` (brew/oss-cad-suite) and run the
   full P&R before schematic capture; it may force pin/bank choices (TMDS pins
   should sit in one bank, true LVCMOS33D-capable pairs).
5. **Repo hygiene for learners**: `AruviCore/io/uart.v`, `timer.v`,
   `interrupt_controller.v`, `text_video.v`, `framebuffer_dumper.v`,
   `AruviCore/memory/mmu.v`, `memory_controller.v` are legacy/unused by the SoC.
   Move to `AruviCore/legacy/` (or mark clearly) so the learning path is
   unambiguous: the SoC parts list is exactly the `fpga/Makefile` RTL list.

### Nice-to-have (not blocking): lowercase font + shift, persistent SD FS,
interrupt-driven PS/2, registered VRAM lookups if 25 MHz pixel timing is tight.

---

## 2. rev-A hardware architecture

Philosophy: **clone the ULX3S's proven analog/power/config blocks; delete
everything our SoC doesn't use.** Every deletion is de-risking. No SDRAM (the
SoC is BRAM-only — 128 KB), no ESP32, no ADC, no audio, no OLED.

### Block list

| # | Block | Part (reference) | Notes |
|---|---|---|---|
| 1 | FPGA | **LFE5UM5G-85F-8BG554I** | Rev-A OPN frozen: ECP5-5G, 85K, speed grade 8, industrial temperature; BG554 requires its own footprint, pinout, and LPF |
| 2 | Power in | USB-C 5V, ESD, polyfuse | one connector for power+FTDI |
| 3 | Rails | **1.2 V** ECP5-5G core, **2.5 V** auxiliary, **3.3 V** I/O, plus selected SERDES rails | Do not copy ULX3S's 1.1 V core setting; VCCIO must rise before or with VCC/VCCAUX; add test points per rail and follow `boards/aruvix-ecp5/power-plan.md` |
| 4 | Clock | 25 MHz 3.3 V oscillator | matches `CLK_HZ`; feeds PLL for video |
| 5 | Config | SPI NOR **W25Q128** on sysCONFIG pins | standalone boot; also programmable via FTDI |
| 6 | USB/JTAG/UART | **FT2232H** + EEPROM (93LC56) | ch A = JTAG (openFPGALoader), ch B = UART (the AruviOS shell) — identical to ULX3S flow |
| 7 | HDMI | HDMI-A connector, 4 TMDS pairs from LVCMOS33D pins + series R (ULX3S "GPDI" style), ESD array | DVI signaling; 100 Ω diff routing |
| 8 | microSD | micro-SD socket, SPI mode wiring | → SoC `spi_*` port (`0x10003000`) |
| 9 | Keyboard | **USB-A socket wired for PS/2 protocol** (ULX3S trick): D+/D− → `ps2_clk/ps2_dat`, 3.3 V pullups, 5 V VBUS | most wired keyboards still fall back to PS/2; zero USB stack needed |
| 10 | UI | 8 LEDs, 2 buttons (reset + user), power LED | `led[7:0]`, `rst_n_btn` |
| 11 | Expansion | 2× PMOD (12-pin) | escape hatch for future peripherals |
| 12 | Debug | JTAG header (backup), testpoints: rails, TX/RX, SPI, PS/2, one TMDS pair | first-board insurance |
| 13 | Optional high-speed link | One SFP+ cage on DCU0 channel 0 | Up to the FPGA's 5 Gb/s limit; first target is 1.25 Gb/s loopback/SGMII; normal computer operation does not depend on it |

### Board specs

- **6-layer impedance-controlled PCB**: initial target Sig / GND / Sig / PWR /
  GND / Sig. Finalize the stack and 100 Ohm differential geometries with the
  fabricator for both TMDS and SERDES.
- CABGA554 is a 23 mm, 0.8 mm-pitch depopulated package. Lattice documents a
  four-layer escape with 4 mil trace/space and 7 mil via drills; six layers are
  selected for cleaner rails, reference planes, and high-speed routing margin.
- **Assembly: JLCPCB SMT** for at least FPGA + FT2232H + regulators (no
  hand-soldered BGA on a first board). Connectors can be hand-soldered.
- Size target ~ 100×70 mm, provisional until SFP+ cage and connector placement.

### Pin-planning rules (feed into the board top + .lpf)

- TMDS: 4 adjacent LVCMOS33D-capable diff pairs, same bank, short route to HDMI.
- 25 MHz osc → a PCLK-capable input pin (PLL source).
- sysCONFIG SPI pins → W25Q128 (fixed pins, check ECP5 sysCONFIG appendix).
- JTAG fixed pins → FT2232H ch A.
- Everything else (LEDs, UART, SD-SPI, PS/2, PMOD) is fabric-routable — let
  layout convenience drive the choice, then write the `.lpf` to match.

---

## 3. Budget (~$3000)

| Item | Est. |
|---|---|
| Bench: iron, hot-air, multimeter, USB microscope, flux/tweezers/wick | $350 |
| Entry scope (used Rigol DS1054Z-class) + cheap logic analyzer | $450 |
| Rev-A: 5× 6-layer impedance-controlled assembled boards + parts | $1000–1500 |
| Practice board (2-layer, learn the flow, see §4) | $60 |
| Rev-B respin (assume one) | $1000–1500 |
| Connectors, cables, SD cards, keyboards, spares | $150 |
| Contingency | ~$600 |

---

## 4. Roadmap (learning-first)

**Phase 0 — freeze the RTL contract (this week, in sim/synth):**
`fpga/board_top.v` = `aruvix_soc` + `EHXPLLL` + TMDS + `hdmi_out`; install
nextpnr-ecp5; full P&R at 25/125 MHz; write the rev-A `.lpf` skeleton. Also the
`AruviCore/legacy/` cleanup. *Output: the exact netlist ports the PCB must wire.*

**Phase 1 — KiCad bootcamp on the reference design (1–2 weeks):**
Import/read the ULX3S KiCad project subsystem-by-subsystem (power → config →
FTDI → HDMI). For each: redraw the block yourself in a scratch schematic and
write one page of notes ("why every component exists"). These notes become
learning-platform docs (`docs/hw/`).

**Phase 2 — practice PCB (~$60, 2 weeks):**
A 2-layer FT2232H breakout (USB → JTAG+UART pins). Small, hand-solderable,
teaches the *entire* flow — schematic, layout, DRC, gerbers, JLC order, USB
bring-up — on a board where mistakes cost $10, and it doubles as a JTAG/UART
probe for rev-A. *Skippable if impatient, but strongly recommended for a first
board.*

**Phase 3 — rev-A schematic (2–3 weeks):**
Block-by-block per §2, ULX3S open beside it. ERC clean. Then a formal review:
every FPGA ball cross-checked against the `.lpf` + board top ports (I can do
this check exhaustively), power tree walked, config chapter of the ECP5
datasheet re-read against sysCONFIG wiring.

**Phase 4 — layout + DRC (2–3 weeks):**
Placement (power edge, HDMI short, FTDI near USB), BGA fanout, TMDS pairs,
decoupling per rail per datasheet. JLC DFM check.

**Phase 5 — fab + assembly (~3 weeks lead) & bring-up (bottom-up):**
1. Rails at bench supply, current-limited (expect ~mA idle, no shorts)
2. FT2232H enumerates on USB
3. `openFPGALoader --detect` reads the ECP5 IDCODE ← *the board is alive*
4. Blink bitstream → LEDs
5. `soc_selftest` → LED 0xA5 + "OK" on UART
6. AruviOS boots → shell over UART
7. SD, HDMI on a monitor, keyboard → **`term` on your own board**
8. Flash W25Q128 → standalone boot, no PC attached

Each step has a pass criterion and only adds one subsystem — any failure is
localized. Testpoints from §2 exist for exactly this.

---

## 5. Risk register (first-board honesty)

| Risk | Mitigation |
|---|---|
| BGA assembly defects | JLC SMT assembly + X-ray option; don't hand-solder the FPGA |
| Power tree error kills FPGA | current-limited first power-up; testpoints; copy ULX3S values exactly |
| TMDS signal integrity | impedance-controlled stackup, matched pairs, this block is copied from a working design |
| sysCONFIG wiring wrong (won't configure) | JTAG is an independent config path — board is still usable while debugging flash boot |
| Pinout mismatch RTL↔PCB | the board top + `.lpf` are frozen in Phase 0 and cross-checked ball-by-ball in Phase 3 |
| Schedule/beginner mistakes | practice board in Phase 2; budget already assumes a rev-B |
| No known-good hardware to compare | sim testbenches ARE the golden reference — every subsystem has a PASS test the board must reproduce |

---

## 6. Learning-platform framing

Each phase produces a teachable artifact: Phase 1 notes → "how an FPGA board
works, block by block"; Phase 2 → "your first PCB"; Phase 4 → "BGA layout
walkthrough"; Phase 5 → "bring-up log". Combined with the existing
compiler/OS/RTL docs, the repo then covers transistor-adjacent to compiler:
**PCB → FPGA → CPU → assembler → compiler → OS → shell** — one place, end to end.
