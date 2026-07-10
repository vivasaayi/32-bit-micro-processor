# Cross-check C tests

Self-checking C programs that run bare-metal on the Aruvi core (and QEMU).

They rely on the AruviCompiler runtime changes that make C self-checking
possible on bare metal:

- **`putchar` is memory-mapped** — it writes the low byte of its argument to the
  UART at `0x10000000` instead of issuing an OS syscall (`ecall`), so output
  works with no operating system.
- **`_start` ends with `ebreak`** after `main` returns, halting the Aruvi core
  (and exiting QEMU) cleanly.

Each program prints `PASS\n` or `FAIL\n`; a run passes iff the captured UART
output contains `PASS`.

## Build & run

```
AruviCompiler/ccompiler arith_check.c -o out.s      # C -> RISC-V asm
AruviAsm/assembler out.s -o out.hex                 # asm -> hex (or use GNU as)
# run out.hex on the Aruvi core (iverilog testbench, +hexfile=/+uartfile=)
```

`putchar` is provided by the runtime, so declare it as a prototype
(`void putchar(int c);`) — the compiler skips emitting a body for it.

## Known AruviCompiler codegen limitations (see the review doc)

The runtime/self-check mechanism is solid, but AruviCompiler's code generator
still miscompiles several constructs. These tests deliberately avoid them:

- `for`/`while` loops (wrong results),
- recursion and multi-argument functions (wrong argument/stack handling),
- functions with early `return` in the middle,
- hex integer literals and some bitwise expressions.

Reliable today: integer arithmetic (`+ - * / %`) with decimal literals,
single-argument helper functions, and `if`/`else`. See
`_reviews/processor/riscv_architecture_review.md` §6 for detail.
