/*
 * AruviOS RV32 Linker Script — AruviX synthesizable SoC (fpga/aruvix_soc.v)
 *
 * The SoC core resets its PC to 0x00008000 and has 128 KB of on-chip block RAM
 * (byte addresses 0x0..0x1FFFF). Firmware is loaded into the RAM at word index
 * 0x2000 (= byte 0x8000), so .text must start exactly at 0x8000 — mirrors
 * temp/link_aruvi.ld, the linker the hand-written firmware uses.
 *
 * Layout: everything lives in [0x8000, 0x20000). The 32 KB below the entry
 * (0x0..0x8000) is left unused for rev-A simplicity. The kernel + a 16 KB stack
 * must fit in the remaining 96 KB.
 */

OUTPUT_ARCH(riscv)
ENTRY(_entry)

MEMORY
{
    RAM (rwx) : ORIGIN = 0x00008000, LENGTH = 96K   /* 0x8000 .. 0x20000 */
}

SECTIONS
{
    /* Boot code must come first — _entry is the very first instruction at 0x8000 */
    .text : {
        *(.text.entry)
        *(.text .text.*)
    } > RAM

    .rodata : ALIGN(4) {
        *(.rodata .rodata.*)
        *(.srodata .srodata.*)
    } > RAM

    .data : ALIGN(4) {
        *(.data .data.*)
        *(.sdata .sdata.*)
    } > RAM

    .bss : ALIGN(4) {
        _bss_start = .;
        *(.bss .bss.*)
        *(.sbss .sbss.*)
        _bss_end = .;
    } > RAM

    /* Kernel stack: 12 KB, grows downward from _stack_top. (The user-program
     * stack is separate — proc.rs USER_STACK in .bss.) Kept modest because the
     * kernel + ~41 KB BSS already fills most of the 96 KB window. */
    . = ALIGN(16);
    _stack_bottom = .;
    . += 12K;
    _stack_top = .;

    /DISCARD/ : {
        *(.eh_frame)
        *(.comment)
        *(.note*)
    }
}

/* Fail the build LOUDLY if code + data + stack no longer fits the 128 KB RAM
 * (a bare `. += N` is NOT bounds-checked against the region, so without this an
 * overflow silently puts the stack pointer outside RAM and corrupts early
 * frames — which looks like the shell mysteriously ignoring commands). */
ASSERT(_stack_top <= 0x00020000,
       "AruviOS SoC image overflows the 128 KB RAM: shrink .bss or the stack")
