# AruviX on Xilinx (PYNQ-Z1/Z2, Zynq xc7z020)

> **STATUS: PARKED (2026-07-05).** The RTL port below is complete and
> vendor-agnostic. Building it is deferred to a **dedicated Windows Vivado
> machine** (owner's choice — cleaner Vivado + JTAG/driver story than the
> headless Linux VPS). The Linux box (`ssh vivado`) stays as an open-source
> build/sim server, NOT for Vivado. When resumed: install Vivado ML Standard on
> Windows, open this dir, resolve the **PL clock source** open question (see
> `pynq_z2.xdc` — PS FCLK vs external oscillator), then run `build_vivado.tcl`.
> Target is **PYNQ-Z2** → use `pynq_z2.xdc` (confirmed pins from the official
> base.xdc; only the clock line is unresolved).


Second FPGA target, alongside the ECP5. Demonstrates that the AruviX SoC is
vendor-portable: `aruvix_soc.v` and all its peripherals are **generic RTL** (no
vendor primitives), so only the *clock generation* changes between vendors —
`EHXPLLL` (ECP5) ↔ `MMCME2_BASE` (Xilinx). That swap is the whole lesson.

## Files

- `clkgen_25.v` — MMCME2_BASE, 125 MHz → 25 MHz (the ECP5 `pll_video.v` twin).
- `aruvix_zynq_top.v` — top: SoC @ 25 MHz, LEDs, UART on a PMOD. HDMI/keyboard/SD
  deferred (the HDMI serializer needs `OSERDESE2`; not in this first bring-up).
- `pynq_z1.xdc` — pin constraints. **VERIFY against the official master XDC.**
  PYNQ-Z2 = same chip, different pins → needs its own `pynq_z2.xdc`.
- `build_vivado.tcl` — headless batch build → `vivado_out/aruvix_pynq.bit`.

## First milestone

The vendor-neutral SoC synthesizes for `xc7z020clg400-1`, LEDs driven by firmware,
AruviOS console on a PMOD UART (USB-serial dongle). The Zynq PS (ARM) is unused —
pure PL. Later: HDMI (via `OSERDESE2`), and eventually AruviCore in the PL next to
the ARM.

## Build (on the Linux box, once Vivado is installed)

```sh
cd fpga
./gen_firmware.sh ../sample_programs/blink/c/blink.c firmware.hex   # or soc_selftest.s
source /tools/Xilinx/Vivado/<ver>/settings64.sh
vivado -mode batch -source xilinx/build_vivado.tcl \
       -tclargs $(pwd)/firmware.hex xc7z020clg400-1
# -> fpga/xilinx/vivado_out/aruvix_pynq.bit  (+ .bin)
```

Copy the `.bit` to the PYNQ board and program the PL (from the board's Linux:
`fpga_manager`/`xmutil`, or in PYNQ Python `Overlay("aruvix_pynq.bit")`).

## Installing Vivado on the build box (headless)

Vivado ML Standard Edition (free; supports xc7z020). Needs a (free) AMD account.

1. On any authenticated browser, download the **Linux Self Extracting Web
   Installer** from amd.com/en/support/downloads (Vivado). It's a small (~300 MB)
   `.bin`.
2. Get it onto the box: `rsync -e ssh <installer>.bin vivado:/root/` (or grab the
   direct authenticated URL and `wget` it on the box).
3. Batch install ONLY the Zynq-7000 device (keeps it ~30–40 GB, not ~300 GB):
   ```sh
   ssh vivado
   chmod +x FPGAs_AdaptiveSoCs_Unified_*_Lin64.bin
   ./FPGAs_AdaptiveSoCs_Unified_*_Lin64.bin -- --batch ConfigGen   # writes a template
   # edit the config: Edition=Vivado ML Standard, Devices=Zynq-7000 only
   ./FPGAs_AdaptiveSoCs_Unified_*_Lin64.bin -- \
       --agree XilinxEULA,3rdPartyEULA --batch Install \
       --config install_config.txt --location /tools/Xilinx
   ```
   (The installer authenticates with your AMD account during download.)
4. `source /tools/Xilinx/Vivado/<ver>/settings64.sh` and `vivado -version`.

The install download + the account auth are the parts only you can do; once
`vivado -version` works, the agent drives the batch build over `ssh vivado`.
