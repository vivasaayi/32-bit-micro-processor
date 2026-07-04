# AruviOS Roadmap (RV32)

Runs on `qemu-system-riscv32` (`-machine virt`). Regression-tested by
`kernel-rv32/run_tests.sh`.

## Done ✅
- **RV32 kernel + UART shell** — interactive command interface.
- **RAM filesystem** — `dir/type/write/append/del/copy/rename/df` (`fs.rs`).
- **Syscalls via `ecall`** — a real M-mode trap handler (`trap.S`) services
  `sys_putchar`/`sys_getchar`/`sys_exit`, the DOS-style `INT 21h` model.
- **Run compiled C programs** — AruviCompiler `-os` mode + a program loader
  (`proc.rs`); `nqueens`, `tree` (malloc/heap), `sort` run as processes.
- **Cooperative multitasking** — round-robin scheduler with a real context
  switch (`task.rs`); `tasks` demo.
- **Terminal graphics** — canvas + Bresenham line + midpoint circle over UART
  (`gfx.rs`); `anim` animation demo.

## Next
- [ ] **FPGA port** — the synthesizable SoC is TX-only; wire the RX-capable
      `AruviCore/io/uart.v` into a "full SoC", retarget the linker to 128 KB,
      and boot the shell on the ULX3S. (Deferred until boards are in hand.)
- [ ] **Preemptive scheduling** — wire `timer.v` + interrupt controller for
      timer-driven task switches (lets multiple C programs run concurrently).
- [ ] **File I/O syscalls** — let programs open/read/write files on the RAM disk.
- [ ] **Pixel graphics** — an HDMI/DVI framebuffer on the ULX3S `gpdi` port; the
      `gfx` primitives port directly to a pixel buffer.
- [ ] **Persistent storage** — SPI flash filesystem so files survive reboot.
