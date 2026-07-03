/*
 * C "hello world" for real silicon: blink the 8 LEDs on the AruviX SoC (ULX3S).
 *
 * The LED register is memory-mapped at 0x10001000 (see fpga/aruvix_soc.v). We
 * take a pointer straight to it (int -> pointer is allowed by AruviCompiler, so
 * no cast is needed), write a pattern, spin in a delay loop, toggle, and repeat.
 *
 * DELAY sets the blink rate. At the SoC's ~3.125 MHz core clock this value gives
 * a slow, clearly visible blink; the simulation testbench uses a much smaller
 * value (see blink_sim.c) so a few toggles fit in the cycle budget.
 */
int main(void) {
    int *led = 0x10001000;      /* GPIO / LED register */
    int state = 0;
    int i;
    while (1) {
        *led = state;
        state = state ^ 0xFF;   /* flip all 8 LEDs */
        for (i = 0; i < 300000; i++) {
            /* burn cycles */
        }
    }
    return 0;
}
