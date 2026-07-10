# Interrupt-driven demo: a single trap handler dispatches on mcause to two
# sources that now coexist in the SoC —
#   - machine timer  (mcause 7):  heartbeat, bumps the LED counter + re-arms
#   - UART RX ready   (mcause 11): reads the byte and echoes it on TX
# The main loop only spins; everything happens in interrupt context. Receiving
# '#' halts. This is the ISR skeleton the AruviOS HAL will build on.
#
#   UART  0x10000000 : +0 TX/busy, +4 RX {valid(bit8), byte}
#   GPIO  0x10001000 : LEDs
#   TIMER 0x10002000 : +0 mtime_lo, +8 mtimecmp_lo, +12 mtimecmp_hi
#
# Main loop uses s-registers; ISRs use only t-/a-registers, so no save/restore.
    .equ UART,  0x10000000
    .equ GPIO,  0x10001000
    .equ TIMER, 0x10002000
    .equ TICK,  250             # timer period in core-clocks (fits addi's 12-bit imm)

.section .text
.globl _start
_start:
    la    t0, trap
    csrw  mtvec, t0
    li    s0, UART
    li    s1, GPIO
    li    s2, TIMER
    li    s3, 0                 # heartbeat counter (shown on LEDs)

    lw    t0, 0(s2)             # arm timer: mtimecmp = mtime + TICK
    addi  t0, t0, TICK
    sw    t0, 8(s2)
    sw    zero, 12(s2)

    csrsi mstatus, 8            # enable machine interrupts (MIE)
loop:
    j     loop                  # spin; ISRs drive all progress

    .align 2
trap:
    csrr  t0, mcause
    andi  t0, t0, 0x1f          # low bits = cause code
    li    t1, 11
    beq   t0, t1, uart_isr      # machine-external (UART RX)
    li    t1, 7
    beq   t0, t1, timer_isr     # machine-timer
    mret                        # unknown -> ignore

timer_isr:
    addi  s3, s3, 1
    sw    s3, 0(s1)             # LEDs = heartbeat
    lw    t2, 0(s2)             # re-arm mtimecmp = mtime + TICK
    addi  t2, t2, TICK
    sw    t2, 8(s2)
    mret

uart_isr:
    lw    t2, 4(s0)            # read RX {valid, byte} (clears the RX interrupt)
    andi  a0, t2, 0xff
    li    t3, '#'
    beq   a0, t3, done         # sentinel -> stop
txwait:
    lw    t4, 0(s0)           # wait TX not busy
    andi  t4, t4, 1
    bnez  t4, txwait
    sb    a0, 0(s0)           # echo the byte
    mret
done:
    ebreak
