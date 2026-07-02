# Blink an LED on the ULX3S (end to end)

This is the "hello world" of the AruviX hardware layer: a program you wrote,
assembled with your own toolchain, running on your own RISC-V core, on a real
FPGA, blinking a physical LED.

## The stack (every layer, top to bottom)

```
blink.s  (RISC-V assembly)
  └─ AruviAsm / riscv64-elf-as         -> machine code
       └─ baked into block RAM          (fpga/gen_firmware.sh -> firmware.hex)
            └─ aruvix_soc.v             CPU + RAM + GPIO + UART (Verilog)
                 └─ yosys synth_ecp5    -> netlist
                      └─ nextpnr-ecp5   -> placed & routed (meets timing)
                           └─ ecppack   -> aruvix.bit
                                └─ openFPGALoader -> ULX3S ECP5 -> LED blinks
```

## Build the bitstream (no board needed)

```sh
source ~/oss-cad-suite/environment          # tools on PATH
cd fpga
make DEVICE=85k                             # or 45k / 25k / 12k to match your board
# -> fpga/aruvix.bit
```

`make` assembles `sample_programs/blink/assembly/blink.s`, bakes it into the SoC
block RAM at the reset address (0x8000), synthesizes, places & routes, and packs
the bitstream. Use `FW_SRC=path/to/prog.s` to bake a different program.

## Flash it (board required)

```sh
cd fpga
make flash            # openFPGALoader --board ulx3s aruvix.bit
```

The 8 LEDs blink at ~0.5 Hz. Press the power/reset button to restart.

## What runs

`blink.s` writes an 8-bit pattern to the GPIO register at `0x10001000` (wired to
the LEDs), inverts it, spins in a delay loop, and repeats. The SoC also has a
UART transmitter at `0x10000000` (FTDI USB-serial, 115200 8N1) — write a byte to
send it; read bit 0 for a busy flag (poll before writing the next byte).

## Clock note

The core runs on a divided clock (`clk/8 ≈ 3.125 MHz`) because the single-cycle
RV32M divide makes the critical path too long for the 25 MHz oscillator
(~5 MHz max). This is plenty for a blink and UART. Pipelining the divider (a
future change) would let the core run faster; see the SoC's `core_clk` divider.

## Verify in simulation first

```sh
# SoC self-test: LEDs = 0xA5, UART prints "OK"
iverilog -g2012 -o /tmp/soc.vvp fpga/tb_aruvix_soc.v fpga/aruvix_soc.v \
    AruviCore/cpu/alu.v AruviCore/cpu/register_file.v AruviCore/cpu/cpu_core.v \
    AruviCore/memory/ram.v AruviCore/io/gpio.v AruviCore/io/uart_tx.v
fpga/gen_firmware.sh fpga/soc_selftest.s fpga/soc_selftest.hex
vvp /tmp/soc.vvp +hexfile=fpga/soc_selftest.hex     # expect LED 0xA5, UART "OK"
```
