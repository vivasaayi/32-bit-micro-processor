/* AruviOS user program — AruviX SoC build.
 *
 * The synth SoC has only 128 KB RAM; the kernel occupies [0x8000, 0x20000).
 * User programs live in the 32 KB below the kernel: linked + loaded at 0x1000
 * (see proc.rs USER_LOAD_ADDR for aruvix-soc). Programs are small (a few KB),
 * medlow code model (absolute addressing), so link address == load address.
 * The program stack is provided separately by the kernel (proc.rs USER_STACK).
 */
OUTPUT_ARCH(riscv)
ENTRY(_start)
SECTIONS {
    . = 0x00001000;
    .text   : { *(.text .text.*) }
    .rodata : ALIGN(4) { *(.rodata .rodata.*) }
    .data   : ALIGN(4) { *(.data .data.*) }
    .bss    : ALIGN(4) { *(.bss .bss.*) }
}
