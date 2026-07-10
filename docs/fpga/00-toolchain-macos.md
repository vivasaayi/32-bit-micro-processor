# FPGA toolchain on macOS (ULX3S / Lattice ECP5)

The whole flow is open-source and runs natively on macOS (Apple Silicon). You do
**not** need Vivado/Quartus or a Windows machine for the ULX3S.

## What you need

| Tool | Role | Source |
|------|------|--------|
| `yosys` | RTL synthesis (Verilog → netlist) | `brew install yosys` (has `synth_ecp5`) or oss-cad-suite |
| `nextpnr-ecp5` | place & route | oss-cad-suite |
| `ecppack` (prjtrellis) | netlist → bitstream (`.bit`) | oss-cad-suite |
| `openFPGALoader` | flash the ULX3S over USB | oss-cad-suite (or `brew install openfpgaloader`) |
| `iverilog` / `vvp` | simulation (verify before flashing) | `brew install icarus-verilog` |
| `riscv64-elf-*` | assemble/link firmware | `brew install riscv-gnu-toolchain` (or the AruviAsm assembler) |

## One-shot install: oss-cad-suite (recommended)

This single tarball bundles `yosys`, `nextpnr-ecp5`, `ecppack`, `openFPGALoader`
and more — it removes the pain of assembling these tools individually.

```sh
# Download the latest darwin-arm64 build from
#   https://github.com/YosysHQ/oss-cad-suite-build/releases
# then:
tar -xzf oss-cad-suite-darwin-arm64-*.tgz -C ~/           # -> ~/oss-cad-suite
source ~/oss-cad-suite/environment                        # puts all tools on PATH
```

Add `source ~/oss-cad-suite/environment` to your shell profile (or use the
project's `fpga/env.sh`).

## Verify

```sh
yosys --version
nextpnr-ecp5 --version
ecppack --version
openFPGALoader --detect          # with the ULX3S plugged in via USB
```

## Notes

- `synth_ecp5` is included in the Homebrew `yosys`, so you can run the
  synthesizability checks in this repo (`make synth-check`) without the full
  suite; you only need `nextpnr-ecp5`/`ecppack`/`openFPGALoader` to produce and
  flash a bitstream.
- The ULX3S ships in several ECP5 sizes (12F / 25F / 45F / 85F). This design
  (~12k LUT, 64 EBR block RAMs, 4 DSP) fits **45F and 85F**. Check your board's
  silkscreen and pass the matching `--45k`/`--85k` to `nextpnr-ecp5`.
