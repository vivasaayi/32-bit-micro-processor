# Blink all 8 LEDs on the AruviX SoC (ULX3S). GPIO at 0x10001000.
# Delay constant sized for a visible ~10 Hz blink at 25 MHz; reduce for sim.
.section .text
.globl _start
_start:
    li   s0, 0x10001000     # GPIO/LED base
    li   s1, 0              # LED state
blink_loop:
    sw   s1, 0(s0)          # drive LEDs
    xori s1, s1, 0xFF       # toggle all 8
    li   t0, 0x40000        # delay count
delay:
    addi t0, t0, -1
    bnez t0, delay
    j    blink_loop
