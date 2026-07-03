# Blink an LED in C on the ULX3S (the maturity milestone)

The assembly blink ([01-blink.md](01-blink.md)) proved the core runs on real
silicon. This one raises the bar: the **same blink written in C**, compiled by
**AruviCompiler** (our own compiler), running on our core on the FPGA. When C
runs on the hardware, the whole software stack is real.

## The program

`sample_programs/blink/c/blink.c`:

```c
int main(void) {
    int *led = 0x10001000;      /* GPIO / LED register (int -> ptr, no cast) */
    int state = 0;
    int i;
    while (1) {
        *led = state;
        state = state ^ 0xFF;   /* flip all 8 LEDs */
        for (i = 0; i < 300000; i++) { /* delay */ }
    }
    return 0;
}
```

The LED register is memory-mapped at `0x10001000` (see `fpga/aruvix_soc.v`).
AruviCompiler allows assigning an integer address straight to a pointer, so no
cast is needed; `*led = state` compiles to a word store to that address.

## The stack (every layer is ours or open source)

```
blink.c  (C)
  └─ AruviCompiler                       -> RISC-V assembly   (our compiler)
       └─ riscv64-elf-as / -ld           -> machine code      (fpga/gen_firmware.sh)
            └─ baked into block RAM        -> firmware.hex at 0x8000
                 └─ aruvix_soc.v           CPU + RAM + GPIO + UART   (our Verilog)
                      └─ yosys synth_ecp5  -> netlist
                           └─ nextpnr-ecp5 -> placed & routed (meets timing)
                                └─ ecppack -> aruvix.bit
                                     └─ openFPGALoader -> ULX3S -> LEDs blink
```

## Build the bitstream (no board needed)

```sh
source ~/oss-cad-suite/environment      # tools on PATH
cd fpga
make DEVICE=85k                         # C blink is the default firmware now
# -> fpga/aruvix.bit  (timing: core_clk 5.04 MHz PASS at 3.20 MHz required)
```

`gen_firmware.sh` detects the `.c` input, runs AruviCompiler to assembly, then
GNU `as`/`ld` place it at the reset address `0x8000`.

## Flash it (board required)

```sh
cd fpga
make flash            # openFPGALoader --board ulx3s aruvix.bit
```

All 8 LEDs blink. Adjust the `300000` delay constant in `blink.c` for a faster or
slower rate.

## Verify in simulation first (done in CI-style here)

The SoC testbench reports every LED change. Using a reduced delay
(`blink_sim.c`, delay = 300) so several toggles fit the cycle budget:

```sh
iverilog -g2012 -o /tmp/soc.vvp fpga/tb_aruvix_soc.v fpga/aruvix_soc.v \
    AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v AruviCore/io/uart_tx.v
fpga/gen_firmware.sh sample_programs/blink/c/blink_sim.c /tmp/blink_sim.hex
vvp /tmp/soc.vvp +hexfile=/tmp/blink_sim.hex +max_cycles=8000000
# -> LED -> 0xff / LED -> 0x00 / … (45 clean toggles)
```

`blink.c` (delay 300000) is the artifact baked into the bitstream; `blink_sim.c`
(delay 300) is identical logic with a smaller delay so simulation shows the
toggling quickly — the standard practice of using reduced delays in simulation.
