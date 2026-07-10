# UART echo: poll the RX register; when a byte arrives, transmit it back on TX.
# Exercises the full RX -> CPU -> TX path in hardware/sim. Runs forever.
#
#   Memory map:  0x10000000  UART TX data (store) / busy (load bit0)
#                0x10000004  UART RX  (load -> {23'b0, valid(bit8), byte[7:0]})
.section .text
.globl _start
_start:
    li   s1, 0x10000000        # UART base
loop:
    lw   t0, 4(s1)             # read RX register
    srli t1, t0, 8             # bit 8 = valid
    andi t1, t1, 1
    beqz t1, loop              # nothing received -> keep polling
    andi a0, t0, 0xff          # a0 = received byte
txwait:
    lw   t2, 0(s1)             # TX busy status
    andi t2, t2, 1
    bnez t2, txwait            # spin while busy
    sb   a0, 0(s1)             # echo the byte out
    j    loop
