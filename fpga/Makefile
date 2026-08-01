# AruviX SoC -> ECP5 bitstream, fully open-source and macOS-friendly. This is
# the active rev-A board flow. The parked LFCPNX/CertusPro-NX research track
# requires a separate Nexus primitive/Radiant flow.
#
#   make            build the bitstream (firmware -> synth -> pnr -> pack)
#   make board-reva build the standalone computer for the CABGA554 rev-A target
#   make flash      program the ULX3S over USB (openFPGALoader)
#   make FW_SRC=... build with a different firmware program
#
# Rev-A hardware target:
#   DEVICE=um5g-85k PACKAGE=CABGA554 SPEED=8
# The defaults below remain on the known-good ULX3S/BG381 reference. The
# board-reva target uses the generated CABGA554 pin map and dedicated LPF.
# Requires oss-cad-suite on PATH (yosys, nextpnr-ecp5, ecppack, openFPGALoader)
# and the riscv64-elf toolchain for firmware.

TOP      = aruvix_soc
DEVICE  ?= 85k
PACKAGE ?= CABGA381
SPEED   ?= 6
REVA_LPF ?= ../boards/aruvix-ecp5/pinout/aruvix-ecp5.lpf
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
	nextpnr-ecp5 --$(DEVICE) --package $(PACKAGE) --speed $(SPEED) \
	    --json board_top.json --lpf board_r1.lpf --textcfg board_top.config \
	    --report board_top_timing.json
	@echo "timing report: fpga/board_top_timing.json"

board_top.bit: board_top.config
	ecppack board_top.config board_top.bit
	@echo "Standalone-computer bitstream ready: fpga/board_top.bit"

board: board_top.bit

board_top_reva.config: board_top.json $(REVA_LPF)
	nextpnr-ecp5 --um5g-85k --package CABGA554 --speed 8 \
	    --json board_top.json --lpf $(REVA_LPF) --textcfg $@ \
	    --report board_top_reva_timing.json
	@echo "timing report: fpga/board_top_reva_timing.json"

board_top_reva.bit: board_top_reva.config
	ecppack --compress --freq 62.0 --input $< --bit $@
	@echo "Rev-A bitstream ready: fpga/board_top_reva.bit"

board-reva: board_top_reva.bit

board-flash: board_top.bit
	openFPGALoader --board ulx3s board_top.bit

clean:
	rm -f aruvix.json aruvix.config aruvix.bit $(FIRMWARE) \
	      board_top.json board_top.config board_top.bit board_top_timing.json \
	      board_top_reva.config board_top_reva.bit board_top_reva_timing.json

.PHONY: all flash clean board board-reva board-flash
