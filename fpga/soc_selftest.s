# SoC self-test: LEDs=0xA5, transmit "OK\n" on the UART (polling busy), then halt.
.section .text
.globl _start
_start:
    li   s0, 0x10001000     # GPIO/LED
    li   t0, 0xA5
    sw   t0, 0(s0)          # LEDs = 0xA5
    li   s1, 0x10000000     # UART TX / status
    li   a0, 79             # 'O'
    call putc
    li   a0, 75             # 'K'
    call putc
    li   a0, 10             # '\n'
    call putc
    ebreak
# putc: wait until UART not busy, then write a0
putc:
    lw   t1, 0(s1)          # read busy status
    andi t1, t1, 1
    bnez t1, putc           # spin while busy
    sb   a0, 0(s1)          # transmit byte
    ret
