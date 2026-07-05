# Machine-timer interrupt demo: arm mtimecmp, enable interrupts, and let the
# timer ISR drive progress. The main loop just spins — every tick the handler
# increments a counter, shows it on the LEDs, and re-arms the timer. After 5
# ticks it halts (ebreak). Proves: mtvec/mtimecmp/mstatus.MIE, trap entry to the
# handler, and MRET resuming the interrupted code.
#
#   Timer:  0x10002000 mtime_lo, +4 mtime_hi, +8 mtimecmp_lo, +12 mtimecmp_hi
#   GPIO :  0x10001000 LEDs
#
# Convention: the main loop uses only s-registers; the ISR uses only t-registers,
# so no save/restore is needed for this bare-metal demo.
.section .text
.globl _start
_start:
    la    t0, handler
    csrw  mtvec, t0            # trap vector = handler
    li    s0, 0x10002000       # timer base
    li    s1, 0x10001000       # LED base
    li    s2, 0                # tick counter

    # first compare = mtime_now + 500 (hi = 0 so the 64-bit compare is active)
    lw    t0, 0(s0)
    addi  t0, t0, 500
    sw    t0, 8(s0)            # mtimecmp_lo
    sw    zero, 12(s0)         # mtimecmp_hi = 0

    csrsi mstatus, 8           # set mstatus.MIE (bit 3) -> enable interrupts
loop:
    j     loop                 # spin; the timer ISR drives all progress

    .align 2
handler:
    addi  s2, s2, 1            # tick++
    sw    s2, 0(s1)            # LEDs = tick count
    lw    t0, 0(s0)            # re-arm: mtimecmp = mtime_now + 500
    addi  t0, t0, 500
    sw    t0, 8(s0)
    li    t1, 5
    bge   s2, t1, done         # after 5 ticks, stop
    mret                       # resume the interrupted main loop
done:
    ebreak
