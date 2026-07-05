# AruviX -> PYNQ-Z1 Vivado batch build (non-project flow, headless).
#
#   cd fpga && ./gen_firmware.sh <prog> firmware.hex        # bake firmware
#   vivado -mode batch -source xilinx/build_vivado.tcl \
#          -tclargs <abs/path/firmware.hex> [xc7z020clg400-1]
#
# Produces xilinx/vivado_out/aruvix_pynq.bit (+ .bin) and timing/util reports.
# The Zynq PS is unused (pure-PL design); PS-related warnings are expected.

set script_dir [file dirname [file normalize [info script]]]
set root       [file normalize $script_dir/../..]
set fw   [expr {[llength $argv] > 0 ? [lindex $argv 0] : "$root/fpga/firmware.hex"}]
set part [expr {[llength $argv] > 1 ? [lindex $argv 1] : "xc7z020clg400-1"}]
set outdir $script_dir/vivado_out
file mkdir $outdir

puts "AruviX Vivado build: part=$part firmware=$fw"

# ---- sources: the vendor-neutral SoC + the Xilinx top/clock ----
read_verilog -sv [list \
    $root/AruviCore/cpu/alu.v \
    $root/AruviCore/cpu/register_file.v \
    $root/AruviCore/cpu/cpu_core.v \
    $root/AruviCore/memory/ram.v \
    $root/AruviCore/io/gpio.v \
    $root/AruviCore/io/uart_tx.v \
    $root/AruviCore/io/uart_rx.v \
    $root/AruviCore/io/mtimer.v \
    $root/AruviCore/io/spi_master.v \
    $root/AruviCore/io/video_timing.v \
    $root/AruviCore/io/text_vram.v \
    $root/AruviCore/io/ps2_kbd.v \
    $root/fpga/aruvix_soc.v \
    $root/fpga/xilinx/clkgen_25.v \
    $root/fpga/xilinx/aruvix_zynq_top.v \
]
read_xdc $script_dir/pynq_z1.xdc

# ---- synth: bake the firmware path into the BRAM ($readmemh in ram.v) ----
synth_design -top aruvix_zynq_top -part $part \
    -generic FIRMWARE=$fw -generic FONT_FILE=""

opt_design
place_design
phys_opt_design
route_design

report_utilization      -file $outdir/utilization.rpt
report_timing_summary   -file $outdir/timing.rpt
set wns [get_property SLACK [get_timing_paths -max_paths 1 -nworst 1 -setup]]
puts "==== WNS (worst setup slack): $wns ns ===="

write_bitstream -force $outdir/aruvix_pynq.bit
# .bin for PYNQ/fpga_manager loading from Linux on the board
write_cfgmem -force -format bin -interface smapx32 -disablebitswap \
    -loadbit "up 0 $outdir/aruvix_pynq.bit" $outdir/aruvix_pynq.bin
puts "==== bitstream: $outdir/aruvix_pynq.bit (+ .bin) ===="
