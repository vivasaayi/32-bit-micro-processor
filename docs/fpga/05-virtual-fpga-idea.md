# Parked idea — AruviFabric: a virtual FPGA (FPGA-on-FPGA)

Status: **parked** (2026-07-05). Zero hardware impact — pure fabric-internal
RTL, no pins, no schematic change — so it can be picked up any time without
perturbing the frozen rev-A board contract. Not on the critical path.

## The concept

An FPGA is a grid of **LUTs** (truth tables in tiny RAM), **flip-flops**, and
**routing muxes**, all steered by configuration bits. We can build that grid out
of ordinary logic on the ECP5 — an **FPGA overlay** / soft fabric. The CPU then
programs it at runtime:

```
AruviOS ──MMIO──> config shift-chain ──> virtual fabric (vLUTs + vFFs + switch muxes)
                                              │ built out of...
                                        real ECP5 LUTs/FFs
```

- A **virtual LUT4** = a 16-bit config register + a 16:1 mux selected by 4 inputs.
- A **routing switch** = a mux whose selects are config bits.
- All config bits form one long shift chain (like a real bitstream), exposed at
  an MMIO port (proposed `0x10008000`: config data/strobe + virtual-pin regs).
- Virtual I/O pins map to GPIO/LEDs so a fabric circuit drives real hardware,
  and the CPU can read virtual pins back (a student circuit computes; the OS
  prints the answer).

Precedents: **ZUMA** (open-source embedded FPGA overlay), **FABulous** /
**OpenFPGA** (eFPGA fabric generators), commercial eFPGA IP (QuickLogic, Flex
Logix). Established architecture, not a stunt.

Pleasing symmetry: the config shift-chain is conceptually the same mechanism as
the ECP5's own sysCONFIG (the flash-boot path studied in `docs/hw/`).

## Why it fits the platform thesis

"Learn end to end in one place." The stack already teaches compiler → assembler
→ CPU → OS → peripherals → PCB. The one opaque layer is **the FPGA fabric
itself** — students use LUTs without seeing one. AruviFabric opens it, and
spawns the whole toolchain lesson in miniature:

1. **AruviFabric** (RTL): tile grid = LUT4 + FF + switch-box muxes + config chain.
   Fully sim-able + synthesizable (same testbench discipline as the rest).
2. **`.abit`** mini bitstream: students hand-assemble one for a 2-LUT circuit and
   understand *every bit* — the way AruviAsm taught machine code.
3. **AruviRoute** (optional, later): a toy place-and-route, a few hundred lines,
   so yosys/nextpnr stop being magic.
4. **OS integration**: `fload`/`fpoke`/`fpins` shell commands.

## The cost, and why the "no" is the best lesson

Overlays pay ~**30–100 real LUTs per virtual LUT** and run ~10–20× slower. That
tax is the *fundamental economics of programmable logic*, and hitting it
firsthand teaches three deep truths:
- It's why real FPGAs have **hard blocks** (real SRAM/EBR, DSPs, PLLs) instead of
  building everything from LUTs — the moment a student asks "where does my
  fabric keep a register file?", they've discovered why the ECP5 die looks the
  way it does.
- It's the **FPGA-vs-ASIC** efficiency gap in miniature (same configurability tax).
- It's **why emulation exists** — when a design is too big to overlay, you
  simulate it (iverilog / AruviEmulator).

### What fits beside the SoC (11.7K / 44K LUT4 used on the 45F)

| Fabric | vLUTs | ~Real LUT cost | Student circuits |
|---|---|---|---|
| 4×4 | 16 | ~1K | gates, adders, 4-bit counter |
| **8×8** | 64 | ~3–5K | FSMs, PWM, traffic light, UART bit engine |
| 16×16 | 256 | ~15–20K | serious circuits… + the stretch goal below |

### What does NOT fit: AruviCore itself

AruviCore is ~7–8K real LUTs. Overlaying it needs ~8K vLUTs × 30–100 =
**~240K–800K real LUTs** — 5–20× the biggest ECP5 (85F ≈ 84K), before routing
blowup, and it has no fabric equivalent for its 128 KB RAM or single-cycle
divide. **Not physically possible on any buyable chip.** The virtual fabric's
inhabitants are *student circuits*, not AruviCore. (Why the big CPU can't fit
*is* the curriculum.)

### Stretch "Everest" (someday, genuinely hard)

**SERV** — the bit-serial RISC-V core, famously ~200–300 LUTs (one bit/cycle to
be tiny). A 16×16 fabric + one virtual hard block (a small RAM for the register
file — teaching point #1 made concrete) could *conceivably* host a SERV-class
core: **a RISC-V CPU running inside a virtual FPGA running inside a real FPGA**,
at a few kHz. Physically plausible (unlike AruviCore-in-fabric). Overlay routing
for 256 LUTs is where toy fabrics usually die — this is a mountain, not week two.

## Suggested first step when unparked

4×4 prototype (≈ one afternoon of RTL + testbench): tiles of 1 LUT4+FF each,
nearest-neighbor routing, MMIO config chain, 4 virtual inputs from a register,
4 virtual outputs to LEDs. Prove it by hand-crafting an `.abit` for a 2-bit
counter and watching it count in sim. Then scale to 8×8 and write the learning
doc. Run the fabric at the core clock (3.125 MHz) — overlay slowness is moot.
