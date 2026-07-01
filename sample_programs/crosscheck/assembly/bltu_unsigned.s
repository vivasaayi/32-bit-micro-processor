# bltu_unsigned: self-checking RV32IM test
.section .text
.globl _start
_start:
    li a1, 0
    li t2, 1
    li t3, -1
    bltu t2, t3, bltu_ok
    li a0, 1
    j bltu_done
    bltu_ok:
    li a0, 0
    bltu_done:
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
