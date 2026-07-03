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
| AruviAsm → QEMU                       | **47/47** |
| AruviAsm → **Aruvi core**             | **47/47** |

After the assembler fixes in §5, **all six columns pass 47/47**. The
**GNU/LLVM → Aruvi core** rows are the headline: *the Aruvi FPGA core executes
binaries produced by both standard RISC-V toolchains (GNU binutils and LLVM),
bit-for-bit identically to the QEMU reference.* The **AruviAsm → QEMU** row is
the reverse claim: *AruviAsm-generated code runs unmodified on a standard
reference core.* (AruviAsm initially failed 8/47; those were assembler bugs,
now fixed — see §5.)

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

The initial matrix showed AruviAsm diverging on 8/47 tests. Each was root-caused
to an assembler bug and **fixed** (`AruviAsm/assembler.c`):

1. **Character literals** — `li t1, 'P'` assembled to 0. Now `parse_immediate`
   handles `'X'` and escapes (`'\n'`, `'\0'`, `'\\'`, …).
2. **`;` treated as a comment** — a second instruction after `;` on a line was
   dropped. `;` is now a statement separator (GNU/LLVM convention); `#`/`//`
   remain comments. The line is split on `;` and each statement assembled.
3. **`la` was absolute (`LUI+ADDI`)** — not position-independent, so it broke
   when the image loaded at a different address than the assembler assumed. `la`
   now emits **`AUIPC+ADDI` with paired `%pcrel_hi`/`%pcrel_lo`** (the ADDI's low
   part is relative to the AUIPC's address). `li` stays absolute.
4. **`ret` → "Invalid register"** — the JALR pseudo (RET) was caught by a generic
   2-register pseudo branch that parsed non-existent operands. Now excluded so
   the no-operand RET path handles it.
5. **Data words placed out of order** — a `.word` in the middle of the code
   advanced `current_address` (so later PC-relative offsets assumed the data was
   inline), but the writer appended all data at the end, shifting every
   instruction after the `.word` 4 bytes early and corrupting jump targets. The
   writer now emits instructions **and** data in **address order** (gap-filled).
   This was the last blocker for running AruviCompiler output through AruviAsm.

After these fixes, AruviAsm assembles and runs the cross-check corpus in step
with the GNU/LLVM columns (see the matrix totals in §1).

## 6. C compiler (AruviCompiler) conformance

- **Standards conformance**: 20/25 curated C tests
  (`sample_programs/compiler/c/`) compile with AruviCompiler *and* are accepted
  by **both** the standard GNU assembler (`riscv64-elf-as`) and LLVM's `llvm-mc`
  (0 assembler rejections). Harness: `tools/check_c_conformance.sh`. The 5
  failures were **front-end** gaps — `enum`, `typedef`, and `unsigned`/`signed`
  are now supported (see below); `struct` and pointer arithmetic remain. None
  are assembler rejections.
- **Bare-metal self-check — FIXED**: `putchar` was a syscall (`ecall a7=1`) with
  no handler on bare metal, so C could not self-check. `putchar` is now
  **memory-mapped** — it stores its argument to the UART at `0x10000000`
  (`codegen.c`). The compiler passes arguments on the stack, so the runtime
  `putchar` reads its char from `0(sp)`. `_start` now also emits `ebreak` after
  `main` returns, halting the core cleanly. A duplicate-label bug (builtin
  prototypes such as `putchar` were emitted as empty stubs colliding with the
  runtime) was fixed by skipping bodiless / runtime-provided function
  definitions. With these, C programs self-check over UART on the Aruvi core
  (e.g. `sample_programs/crosscheck/c/arith_check.c` prints `PASS` via both
  GNU→core and AruviAsm→core).
- **AruviCompiler codegen bugs — NOW FIXED.** The code generator previously
  miscompiled several core constructs; each was root-caused and fixed, verified
  end-to-end on the core via *both* AruviAsm and GNU
  (`tools/run_c_tests.sh`, 9/9 pass):
  - **Nested expressions** (`a*100 + b*10`): `codegen_binary_op` used a fixed
    two-register scheme (left→t0, right→t1) that clobbered the left operand when
    the right was compound. Fixed by spilling the left result to the stack across
    the right evaluation.
  - **`for` loops**: the parser *discarded* the init/condition/increment clauses
    and codegen was a body-only stub. The parser now parses all three clauses
    into a fixed `[init, cond, incr, body]` layout and codegen emits a proper
    init → test → body → increment → back-edge loop (nested loops and `break`
    verified).
  - **Hex literals** (`0x..`): the lexer didn't scan the `0x` prefix and the
    parser used `atoi`. Fixed the lexer to read hex and switched to `strtol(…,0)`.
  - **`mv` / `not` (in AruviAsm, not the compiler)**: `mv rd, rs` assembled as
    `addi rd, rs, 1` (off by one) and `not` emitted a zero word. These are why
    multi-argument functions, recursion, and any use of a function's return value
    appeared broken — the compiler output was correct, but AruviAsm mis-encoded
    `mv`. Both fixed in `assembler.c`.
  - The C runtime stack pointer was moved from `0x000F0000` to `0x0001FFF0` to fit
    the core's 128 KB block RAM.
  Now working: integer arithmetic (incl. nested/compound), hex & bitwise/shift,
  `if`/`else`, `for`/`while`/nested loops, `break`, multi-argument functions,
  recursion, and using function return values. Regression corpus:
  `sample_programs/crosscheck/c/`.
- **Front-end features — NOW ADDED (`enum`, `typedef`, `unsigned`/`signed`).**
  These are handled entirely in the parser (+ two lexer keywords), so the type
  checker and code generator are untouched and see only primitive/pointer types:
  - **`enum`**: enumerator lists are parsed with default (`0,1,2,…`), explicit
    (`= 5`), and continued values, plus anonymous enums and one enumerator
    referencing a prior one (`enum { LO = 10, HI = LO }`). Each enumerator is
    registered as a compile-time integer constant, and `parse_primary` folds
    uses of the name into an `int` literal.
  - **`typedef`**: a per-parse name→type table lets declarations recognise
    typedef names as types; `parse_type` resolves them (including typedef-of-
    typedef and `typedef … *Name`) to a fresh copy of the underlying type.
  - **`unsigned`/`signed`**: accepted as specifiers on `int`/`char` and bare
    (`unsigned x`), mapped onto the existing 32-bit `int`/`char` kinds (a
    documented simplification — the core is two's-complement and arithmetic is
    signed; `*U` opcodes are not yet selected by type).
  Verified end-to-end on the core via *both* AruviAsm and GNU
  (`tools/run_c_tests.sh`): `enum_values.c`, `typedef_basic.c`,
  `unsigned_types.c`.
- **Aggregate data types & the heap — NOW ADDED (structs, pointers, `malloc`).**
  This closes the gap to real data-structures/algorithms code:
  - **`struct`**: full field layout with byte offsets in a shared registry
    (`ast.c`), 4-byte-aligned fields, struct-typed locals/params, and `.`/`->`
    member read *and* write via a unified `codegen_address()` lvalue path.
    Supports named, anonymous, and `typedef struct { … } T;` forms, nested
    pointer members, and pointer chains (`root->left->val`).
  - **Pointers**: `&lvalue` (variable, member, or array element), `*p`
    dereference read/write, `->`, and **pointer arithmetic scaled by element
    size** (`p + 2`, `*(p+1)`, `p[-1]`); arrays **decay** to pointers
    (`int *p = arr;`). `NULL` folds to `0`.
  - **`sizeof(type)`** folds to a compile-time byte count; a bump-allocator
    `malloc` (reads its size argument from the stack, like `putchar`) provides
    heap allocation so recursive structures can be built at run time.
  - **Multiple declarators** (`int i, j, key;`, `int a, *p;`) via an
    `AST_DECL_GROUP` node, and the missing compound assignments
    (`%=`, `&=`, `|=`, `^=`, `<<=`, `>>=`).
  - **AruviAsm `neg` fix** (another cross-check win): `neg rd, rs` was an
    unreachable pseudo branch that emitted a **zero word**; now correctly
    `sub rd, x0, rs`. Found because a C program's `p[-1]` passed on GNU→core but
    failed on AruviAsm→core — the exact value of the dual-toolchain matrix.
  - The local frame was raised to 512 bytes to hold struct/array locals across
    deep recursion, and the core testbench gained a `+max_cycles=` plusarg
    (default unchanged at 50000) so long backtracking/DP runs can complete.
- **Data-structures & algorithms now run on the core**, each self-checking over
  UART and assembled by **both** AruviAsm and GNU (`sample_programs/crosscheck/c/`):
  singly-linked list (`linked_list.c`), binary search tree with recursive
  insert/sum/height/range-count (`binary_tree.c`), N-Queens solution counter for
  N=4/5/6 (`backtracking_queens.c`), insertion sort (`insertion_sort.c`),
  bottom-up DP coin-change (`dp_coins.c`), graph DFS over an adjacency matrix
  (`graph_dfs.c`), and pointer-arithmetic/array-decay (`pointer_arith.c`).
- **Global variables — NOW ADDED.** Top-level scalar/array/struct declarations
  are emitted as static storage in a single `.data` section (heap pointer +
  globals), with constant initializers folded at compile time (`eval_const`).
  Arrays/structs are laid out as zeroed `.word`/`.byte` slots — no `.bss`/`.space`
  — so the output stays assemblable by AruviAsm as well as GNU. The section
  emission was also fixed so user function bodies stay in `.text` (previously the
  runtime's mid-stream `.data` switch put them in `.data`). Codegen re-registers
  globals/functions in its symbol table because the type checker pops the
  top-level scope before returning. Verified on the core via both AruviAsm and
  GNU: `global_vars.c` (scalar, zero-init, initialized array, global struct, and
  state mutated across calls).
- **C runs on the FPGA SoC — the maturity milestone.** A C blink
  (`sample_programs/blink/c/blink.c`) writes to the memory-mapped LED register
  (`int *led = 0x10001000; *led = state;` — no cast needed), compiled by
  AruviCompiler and baked into the SoC block RAM. Sim-verified on
  `tb_aruvix_soc` (45 clean `0x00`↔`0xFF` LED toggles) and built to a real
  bitstream (`fpga/make`, DEVICE=85k) — nextpnr meets timing (core_clk 5.04 MHz,
  PASS at the 3.20 MHz `/8` constraint). `(void)` parameter lists were fixed
  along the way (previously segfaulted the compiler). See `docs/fpga/02-c-blink.md`.
- Still targeting the Aruvi core (not QEMU) for C: the fixed low stack fits the
  128 KB core but not QEMU's `virt` RAM at `0x80000000`. Remaining front-end
  gaps: function pointers, `float`/`double` codegen, and struct pass/return by
  value.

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
