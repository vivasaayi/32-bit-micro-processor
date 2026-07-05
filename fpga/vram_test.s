# Text-VRAM bring-up: the CPU writes glyph codes into the memory-mapped text
# buffer, which the video pipeline paints to the (virtual) screen. Clears the
# 80x60 buffer to spaces, then writes "ARUVIX" at the top-left. Halts (ebreak);
# the video side keeps scanning on its own (pixel) clock so the testbench can
# sample the frame.
#
#   VRAM 0x10004000 : one byte per cell, index = row*80 + col

    .equ VRAM,   0x10004000
    .equ NCELLS, 4800          # 80 * 60

.section .text
.globl _start
_start:
    li   s0, VRAM
    li   t1, NCELLS
    li   t2, 0x20              # ASCII space
    mv   t3, s0
clear:
    sb   t2, 0(t3)
    addi t3, t3, 1
    addi t1, t1, -1
    bnez t1, clear

    la   t4, msg
    mv   t3, s0               # start at cell (0,0)
wloop:
    lb   t5, 0(t4)
    beqz t5, done
    sb   t5, 0(t3)
    addi t4, t4, 1
    addi t3, t3, 1
    j    wloop
done:
    ebreak

msg: .asciz "ARUVIX"
