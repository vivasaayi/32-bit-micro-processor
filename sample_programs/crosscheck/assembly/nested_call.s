# nested_call: self-checking RV32IM test
.section .text
.globl _start
_start:
    la   sp, _stktop
    li a0, 3
    call f
    li a1, 12
    j after_f
    f:
    addi sp, sp, -16
    sw ra, 0(sp)
    call g
    addi a0, a0, 2
    lw ra, 0(sp)
    addi sp, sp, 16
    ret
    g:
    slli a0, a0, 1
    addi a0, a0, 4
    ret
    after_f:
    bne  a0, a1, fail
    li   t0, 0x10000000
    li   t1, 80
    sb   t1, 0(t0)
    li   t1, 65
    sb   t1, 0(t0)
    li   t1, 83
    sb   t1, 0(t0)
    li   t1, 83
    sb   t1, 0(t0)
    li   t1, 10
    sb   t1, 0(t0)
    ebreak
fail:
    li   t0, 0x10000000
    li   t1, 70
    sb   t1, 0(t0)
    li   t1, 65
    sb   t1, 0(t0)
    li   t1, 73
    sb   t1, 0(t0)
    li   t1, 76
    sb   t1, 0(t0)
    li   t1, 10
    sb   t1, 0(t0)
    ebreak
.section .bss
    .space 512
_stktop:
    .space 4
