# sh_lh: self-checking RV32IM test
.section .text
.globl _start
_start:
    la s0, buf
    li t2, 65408
    sh t2, 0(s0)
    lh a0, 0(s0)
    li a1, 4294967168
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
buf:
    .word 0
