/* AruviOS user program: linked at the OS load address (see proc.rs). */
OUTPUT_ARCH(riscv)
ENTRY(_start)
SECTIONS {
    . = 0x80100000;
    .text   : { *(.text .text.*) }
    .rodata : ALIGN(4) { *(.rodata .rodata.*) }
    .data   : ALIGN(4) { *(.data .data.*) }
    .bss    : ALIGN(4) { *(.bss .bss.*) }
}
