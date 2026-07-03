# AruviX SoC -> ULX3S (ECP5) bitstream, fully open-source (macOS-friendly).
#
#   make            build the bitstream (firmware -> synth -> pnr -> pack)
#   make flash      program the ULX3S over USB (openFPGALoader)
#   make FW_SRC=... build with a different firmware program
#
# Set DEVICE to match your board: 85k (default), 45k, 25k, 12k.
# Requires oss-cad-suite on PATH (yosys, nextpnr-ecp5, ecppack, openFPGALoader)
# and the riscv64-elf toolchain for firmware.

TOP      = aruvix_soc
DEVICE  ?= 85k
PACKAGE ?= CABGA381
# Firmware defaults to the C blink (compiled by AruviCompiler -> GNU as/ld inside
# gen_firmware.sh). Override for the assembly blink or any other program, e.g.
#   make FW_SRC=../sample_programs/blink/assembly/blink.s
FW_SRC  ?= ../sample_programs/blink/c/blink.c
FIRMWARE = firmware.hex

RTL = ../AruviCore/cpu/alu.v ../AruviCore/cpu/register_file.v \
      ../AruviCore/cpu/cpu_core.v ../AruviCore/memory/ram.v \
      ../AruviCore/io/gpio.v ../AruviCore/io/uart_tx.v aruvix_soc.v

all: aruvix.bit

$(FIRMWARE): $(FW_SRC) gen_firmware.sh
	./gen_firmware.sh $(FW_SRC) $(FIRMWARE)

aruvix.json: $(RTL) $(FIRMWARE)
	yosys -p "read_verilog -sv -DSYNTHESIS $(RTL); \
	          chparam -set FIRMWARE \"$(FIRMWARE)\" $(TOP); \
	          synth_ecp5 -top $(TOP) -json aruvix.json"

aruvix.config: aruvix.json ulx3s.lpf
	nextpnr-ecp5 --$(DEVICE) --package $(PACKAGE) \
	    --json aruvix.json --lpf ulx3s.lpf --textcfg aruvix.config

aruvix.bit: aruvix.config
	ecppack aruvix.config aruvix.bit
	@echo "Bitstream ready: fpga/aruvix.bit"

flash: aruvix.bit
	openFPGALoader --board ulx3s aruvix.bit

clean:
	rm -f aruvix.json aruvix.config aruvix.bit $(FIRMWARE)

.PHONY: all flash clean
