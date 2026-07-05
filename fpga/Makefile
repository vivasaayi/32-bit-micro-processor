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
      ../AruviCore/io/gpio.v ../AruviCore/io/uart_tx.v \
      ../AruviCore/io/uart_rx.v ../AruviCore/io/mtimer.v \
      ../AruviCore/io/spi_master.v ../AruviCore/io/video_timing.v \
      ../AruviCore/io/text_vram.v ../AruviCore/io/ps2_kbd.v aruvix_soc.v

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

# ---- board_top: the COMPLETE standalone computer (AruviOS + font baked in,
# PLL + DVI serializer). This is the rev-A bitstream; board_r1.lpf carries the
# pinout (currently ULX3S sites, so it also runs on a ULX3S for reference).
#   make board            bitstream
#   make board-flash      program over USB
BOARD_RTL = $(RTL) ../AruviCore/io/tmds_encoder.v pll_video.v hdmi_out.v board_top.v

aruvios.hex: $(wildcard ../AruviOS/kernel-rv32/src/*.rs) ../AruviOS/kernel-rv32/src/linker-soc.ld
	cd ../AruviOS/kernel-rv32 && ./build_user_progs_soc.sh && ./build_soc.sh

fontrom.hex textbuf.hex: gen_fontrom.py
	python3 gen_fontrom.py

board_top.json: $(BOARD_RTL) aruvios.hex fontrom.hex
	yosys -p "read_verilog -sv -DSYNTHESIS $(BOARD_RTL); \
	          synth_ecp5 -top board_top -json board_top.json"

board_top.config: board_top.json board_r1.lpf
	nextpnr-ecp5 --$(DEVICE) --package $(PACKAGE) --speed 6 \
	    --json board_top.json --lpf board_r1.lpf --textcfg board_top.config \
	    --report board_top_timing.json
	@echo "timing report: fpga/board_top_timing.json"

board_top.bit: board_top.config
	ecppack board_top.config board_top.bit
	@echo "Standalone-computer bitstream ready: fpga/board_top.bit"

board: board_top.bit
board-flash: board_top.bit
	openFPGALoader --board ulx3s board_top.bit

clean:
	rm -f aruvix.json aruvix.config aruvix.bit $(FIRMWARE) \
	      board_top.json board_top.config board_top.bit board_top_timing.json

.PHONY: all flash clean board board-flash
