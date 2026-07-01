# factorial: self-checking RV32IM test
.section .text
.globl _start
_start:
    la   sp, _stktop
    li a0, 5
    call fact
    li a1, 120
    j after_fact
    fact:
    li t0, 2
    blt a0, t0, fact_base
    addi sp, sp, -16
    sw ra, 0(sp)
    sw a0, 4(sp)
    addi a0, a0, -1
    call fact
    lw t1, 4(sp)
    mul a0, a0, t1
    lw ra, 0(sp)
    addi sp, sp, 16
    ret
    fact_base:
    li a0, 1
    ret
    after_fact:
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
