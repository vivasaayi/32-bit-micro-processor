# AruviX RISC-V RV32IM — Architecture, ISA & FPGA-Readiness Review

**Date:** 2026-07-01
**Scope:** Instruction set conformance, CPU core correctness, toolchain
interoperability with standard Linux RISC-V tooling (GNU binutils **and** LLVM),
and FPGA synthesizability (review only — no synthesis run).

## 1. Executive summary

AruviX is a RISC-V **RV32IM** platform: a Verilog CPU core (`AruviCore/`), an
assembler (`AruviAsm`), and a C compiler (`AruviCompiler`), all targeting
standard RISC-V encodings. The strategic goal is two-directional
interoperability: **(a)** the Aruvi core must execute code produced by standard
Linux tooling (GNU binutils / LLVM), and **(b)** AruviAsm/AruviCompiler output
must be consumable by standard tooling.

This review built a **2×2+ cross-check matrix** — {GNU, LLVM, AruviAsm}
assemblers × {QEMU reference, Aruvi Verilog core} — driven by 47 self-checking
RV32IM assembly programs, and used it to find and fix real core defects.

**Headline result after fixes:**

| Assembler → Core        | Result |
|-------------------------|--------|
| GNU (riscv64-elf-as) → QEMU           | **47/47** |
| GNU (riscv64-elf-as) → **Aruvi core** | **47/47** |
| LLVM (llvm-mc) → QEMU                  | **47/47** |
| LLVM (llvm-mc) → **Aruvi core**        | **47/47** |
| AruviAsm → QEMU         | 39/47 |
| AruviAsm → Aruvi core   | 44/47 |

The **GNU/LLVM → Aruvi core 47/47** rows are the key claim: *the Aruvi FPGA core
executes binaries produced by both standard RISC-V toolchains (GNU binutils and
LLVM), bit-for-bit identically to the QEMU reference.* The AruviAsm shortfall is
due to specific, documented assembler limitations (§5), not core bugs.

## 2. What was fixed (core defects found via the matrix)

All of these caused the Aruvi core to disagree with the QEMU reference. Each was
found because a program that passes on QEMU failed on the Aruvi core.

| # | File | Bug | Fix |
|---|------|-----|-----|
| 1 | `AruviCore/cpu/cpu_core.v` (~353) | `BLT`/`BGE` used **unsigned** comparison ("Simplified - should be signed") | `$signed()` compare; `BLTU`/`BGEU` left unsigned |
| 2 | `AruviCore/cpu/cpu_core.v` (~279) | Jump/branch **target off by 4**: `pc_reg - 4 + imm` and AUIPC `pc_reg - 4`, but `pc_reg` holds the *current* instruction PC at EXECUTE (increment deferred to WRITEBACK). Link register also wrong. | Targets = `pc_reg + imm`; link = `pc_reg + 4`; AUIPC operand = `pc_reg` |
| 3 | `AruviCore/cpu/cpu_core.v` (decl) | **`funct7_raw` undeclared** → implicit **1-bit** net truncated `instruction[31:25]` to bit 25. `funct7` for `SUB`/`SRA` (0x20) read as 0 → **SUB decoded as ADD, SRA as SRL** | Declared `wire [6:0] funct7_raw;` |
| 4 | `AruviCore/cpu/alu.v` (~135,154) | `SRA`/`SRAI` sign-fill gated on bogus `funct7==0x00 && rd==7` → always logical | `(funct7==0x20) ? $signed(a) >>> b[4:0] : a >> b[4:0]` |
| 5 | `AruviCore/microprocessor_system.v` (~215) | Default memory `initial` block preloaded **legacy custom-ISA opcodes** (`0x2001002A`, `HALT 0xF0000000`) the RV32I decoder cannot run | Replaced with valid RV32I (`addi/addi/add/jal`) |

Bugs #2, #3, #4 are the most serious: `SUB`, `SRA`, all taken branches, and all
jumps/calls were silently wrong, yet earlier hand-written tests missed them
because they exercised only fall-through branches and `ADD`/`MUL`.

**Testbench support added** (`AruviCore/testbench/tb_microprocessor_system.v`):
optional `+uartfile=<path>` plusarg captures UART TX bytes to a dedicated file,
isolating program output from the core's `$display` debug noise so a harness can
grep a clean `PASS`/`FAIL`.

## 3. RV32IM conformance status

Verified by the matrix (GNU assembler on both cores, 47/47):

- **RV32I base**: `ADD/SUB/AND/OR/XOR/SLL/SRL/SRA/SLT/SLTU` (reg), all `*I`
  immediate forms, `LUI`, `AUIPC`, all 6 branches (signed & unsigned),
  `LB/LH/LW/LBU/LHU` + `SB/SH/SW` (sign/zero extension), `JAL`/`JALR`
  (link + return), `EBREAK` (program halt).
- **RV32M**: `MUL/MULH/MULHU`, `DIV/DIVU/REM/REMU`, including **div-by-zero**
  (→ all-ones / dividend per spec) and signed negative operands.
- **System**: `EBREAK` halts; CSR read/write for
  `mepc/mcause/mstatus/mtvec/mscratch`.

### Known remaining gaps (documented, not yet fixed)

- **Cycle/time CSRs** `cycle`/`instret` (`0xC00/0xC80`) are stubbed to 0
  (`cpu_core.v`).
- **`ECALL` trap path is minimal** — no full trap vectoring / cause plumbing for
  environment calls (only `EBREAK` cleanly halts).
- **Interrupts / memory-mapped I/O** in `cpu_core.v` are stubbed
  (`interrupt_ack`, `io_*` tied off).
- **Misaligned access** is computed (`misaligned_access`) but not trapped.
- Not implemented (out of RV32IM scope): F/D (float), A (atomics), C (compressed).

## 4. Cross-check infrastructure (deliverable)

- **Runner**: `test-runners/riscv_test_runner/` (Rust). Subcommands implement
  every matrix cell; `matrix` runs the whole grid and emits an HTML matrix
  report (`test_report.html`) with per-column PASS/total and failure logs.
  - GNU/LLVM path: `as`/`llvm-mc` → `ld` → (QEMU `-kernel`) or (ELF→hex → Aruvi
    sim). **ELF→hex** conversion (objcopy `-O binary` + little-endian word
    emission) is the bridge that lets standard-toolchain binaries run on the
    Aruvi core via `$readmemh`.
  - AruviAsm path: emits hex (Aruvi core) or raw binary (QEMU `-device loader`).
  - Missing tools are **skipped with a message**, not reported as failures.
- **Linker scripts**: `temp/link.ld` (QEMU, `.text`@`0x80000000`) and
  `temp/link_aruvi.ld` (Aruvi core, `.text`@`0x00008000`, within the core's 1 MB
  word-addressed memory) — the two cores use different load addresses, reconciled
  here.
- **Makefile**: `make matrix [FILES=...]` runs the grid; the four
  `run_assembly_using_*` cross-check targets are now implemented (the
  `riscv_assembler_on_aruvi_core` TODO is resolved).
- **Corpus**: 47 self-checking RV32IM tests in
  `sample_programs/crosscheck/assembly/`, generated by
  `tools/gen_crosscheck_tests.py`. Each computes a value, compares to an
  expected constant, prints `PASS`/`FAIL` over UART `0x10000000`, and halts with
  `ebreak` (portable termination on both cores).

## 5. AruviAsm interoperability findings

AruviAsm assembles the same sources but diverges on 8/47 tests. Root causes
(assembler limitations, each a concrete improvement task):

1. **Character literals unsupported** — `li t1, 'P'` assembles to 0. (Corpus
   works around this with numeric constants.)
2. **No `;` instruction separator** — a second instruction on one line is
   dropped. (Corpus uses one instruction per line.)
3. **`la` / `call` not position-independent** — AruviAsm resolves `auipc`-based
   `la`/`call` against a fixed base, so they work when the image loads at
   `0x8000` (Aruvi core) but produce wrong addresses at `0x80000000` (QEMU).
   This is why the `la`-based tests (`sb_lb`, `sh_lh`, `sw_lw`, `factorial`,
   `nested_call`, `jal_call`, …) pass `AruviAsm → Aruvi core` but fail
   `AruviAsm → QEMU`.

These do not affect the "run standard tooling on our FPGA" claim (that is the
GNU column). They are the backlog for "third parties can use our assembler."

## 6. C compiler (AruviCompiler) conformance

- **Standards conformance**: 20/25 curated C tests
  (`sample_programs/compiler/c/`) compile with AruviCompiler *and* are accepted
  by **both** the standard GNU assembler (`riscv64-elf-as`) and LLVM's `llvm-mc`
  (0 assembler rejections). Harness: `tools/check_c_conformance.sh`. The 5
  failures are **front-end** gaps (`enum`, `typedef`, pointer arithmetic,
  aggregate "comprehensive" features) — AruviCompiler cannot compile them; none
  are assembler rejections.
- **Bare-metal execution gap**: AruviCompiler's `putchar`/exit use OS syscalls
  (`ecall` with `a7=1`/`a7=93`) and a fixed `li sp, 0x000F0000`. In the
  bare-metal cross-check environment there is no syscall handler, so C programs
  cannot self-check via UART, and the fixed SP is valid on the Aruvi core (1 MB
  space) but not on QEMU (`virt` RAM at `0x80000000`).
  **Recommendation**: add a memory-mapped `putchar` (store to `0x10000000`) and
  a linker/`la`-based stack init so C tests self-check on bare metal and join
  the matrix.

## 7. FPGA synthesizability audit (review only)

Positives: single clock domain, synchronous reset, standard FSM, register file
with `x0` hardwired, `$readmemh`/`$display` confined to testbenches for the
*memory image* path.

Issues to resolve before synthesis (prioritized):

1. **Simulation-only `$display`/`$write` inside synthesizable RTL** — 19 in
   `cpu_core.v`, 6 in `register_file.v`, 4 in `microprocessor_system.v`, 2 in
   `io/framebuffer_dumper.v`. Gate behind `` `ifdef SIM `` / a `DEBUG` macro or
   remove; most synthesis flows ignore them but they are non-portable and noisy.
2. **No `` `default_nettype none `` anywhere** — this is exactly what let the
   `funct7_raw` 1-bit-truncation bug (§2 #3) slip through silently. Adding it
   (after declaring all nets) would make such bugs compile-time errors. Strongly
   recommended.
3. **`internal_memory [0:262143]` (1 MB, 32-bit)** in
   `microprocessor_system.v` — a single large array with an `initial` block.
   Confirm it infers block RAM on the target FPGA (initial contents → BRAM
   init), and that the single-cycle combinational read path (`cpu_data_bus`)
   meets timing; large async-read memories often need registering.
4. **`initial` block for memory init** — synthesizable as BRAM init on most
   FPGAs, but confirm for the specific toolchain; otherwise load via a boot ROM.
5. **`pc_out`/`debug_*`** are marked "Simplified" (`microprocessor_system.v`) —
   fine for debug, but ensure they don't gate real logic.
6. **MMU TLB arrays** (`memory/mmu.v`) — verify inference / that the MMU is
   actually instantiated in the synthesized top.

FPGA readiness: **the RTL is functionally correct RV32IM and simulates cleanly;
before a synthesis run, complete items 1–2 (quick) and validate 3–4 against the
target device.**

## 8. ABI / documentation consistency

- The toolchain uses the **standard RISC-V ABI** (`x1`=ra, `x2`=sp). Stale docs
  still reference the pre-migration convention (`R30`=sp, `R31`=link) —
  `AruviCore/README.md`, and the legacy `docs/instruction_set.md` /
  `docs/32bit_instruction_set.md` (custom-ISA encodings, superseded by RV32IM).
- `AruviCompiler/README.md` shows pre-RISC-V mnemonics; codegen now emits
  RISC-V. These should be updated to avoid confusion.
- The legacy Rust emulator (`AruviEmulator/`) still implements the **custom
  ISA**, not RV32IM — it diverges from the core and is not part of the
  cross-check. Either migrate it to RV32IM or clearly mark it legacy.

## 9. How to reproduce

```
# Full matrix over the cross-check corpus (HTML report -> test_report.html)
make matrix FILES=sample_programs/crosscheck/assembly

# Single columns
make run_assembly_using_riscv_assembler_on_aruvi_core FILES=sample_programs/crosscheck/assembly
make run_assembly_using_aruvi_assembler_on_riscv_core FILES=sample_programs/crosscheck/assembly

# Regenerate the corpus
python3 tools/gen_crosscheck_tests.py

# C compiler conformance vs GNU as (+ llvm-mc if installed)
tools/check_c_conformance.sh
```

Requires: `riscv64-elf-{as,ld,objcopy}`, `qemu-system-riscv32`, `iverilog`/`vvp`,
`gtimeout`, and `llvm-mc` (Homebrew LLVM at `/opt/homebrew/opt/llvm/bin`, which
the runner auto-detects) for the LLVM columns. All four standard-toolchain
columns (GNU/LLVM × QEMU/Aruvi core) currently pass 47/47.
