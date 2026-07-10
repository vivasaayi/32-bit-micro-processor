# PS/2 keyboard bring-up: poll the keyboard MMIO register and echo each received
# scan code to the UART as two hex digits + space. Loops forever; the testbench
# drives PS/2 frames and checks the echoed codes.
#
#   UART 0x10000000 : +0 TX
#   KBD  0x10006000 : load -> {valid(bit8), scancode[7:0]}; the read consumes it

    .equ UART, 0x10000000
    .equ KBD,  0x10006000

.section .text
.globl _start
_start:
    li   s0, UART
    li   s1, KBD
loop:
    lw   t0, 0(s1)           # read {valid, scancode}
    andi t1, t0, 0x100       # valid?
    beqz t1, loop
    andi s2, t0, 0xff        # scancode
    # high nibble
    srli a0, s2, 4
    call put_nib
    # low nibble
    andi a0, s2, 0xf
    call put_nib
    li   a0, ' '
    call putc
    j    loop

put_nib:                     # a0 = nibble -> ascii hex
    li   t2, 10
    blt  a0, t2, pn_dig
    addi a0, a0, 0x37        # 'A'-10
    j    putc
pn_dig:
    addi a0, a0, 0x30        # '0'
    # fall through to putc
putc:
1:  lw   t3, 0(s0)
    andi t3, t3, 1
    bnez t3, 1b
    sb   a0, 0(s0)
    ret
