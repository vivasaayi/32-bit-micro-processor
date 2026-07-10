# AruviX on PYNQ-Z1 — pin constraints (xc7z020clg400-1).
#
# !!! VERIFY every pin against your board's OFFICIAL master XDC before flashing
# hardware. Source: github.com/Xilinx/PYNQ (boards/Pynq-Z1) or Digilent. The
# clock / LED / button pins below are the well-known PYNQ-Z1 values; the PMOD
# UART pins especially must be checked.
#
# !!! PYNQ-Z2 IS A DIFFERENT BOARD — same chip, DIFFERENT pins for LEDs/buttons/
# PMOD. If you have a Z2, use pynq_z2.xdc (copy this, swap sites from the Z2
# master XDC). Do NOT flash Z2 with Z1 pins.

## ---- 125 MHz PL clock ----
set_property -dict {PACKAGE_PIN H16 IOSTANDARD LVCMOS33} [get_ports clk_125]
create_clock -period 8.000 -name sys_clk_pin [get_ports clk_125]

## ---- 4 user LEDs (LD0..LD3) ----
set_property -dict {PACKAGE_PIN R14 IOSTANDARD LVCMOS33} [get_ports {led[0]}]
set_property -dict {PACKAGE_PIN P14 IOSTANDARD LVCMOS33} [get_ports {led[1]}]
set_property -dict {PACKAGE_PIN N16 IOSTANDARD LVCMOS33} [get_ports {led[2]}]
set_property -dict {PACKAGE_PIN M14 IOSTANDARD LVCMOS33} [get_ports {led[3]}]

## ---- BTN0 as user reset (active high) ----
set_property -dict {PACKAGE_PIN D19 IOSTANDARD LVCMOS33} [get_ports btn_reset]

## ---- AruviOS UART console on PMOD JA (VERIFY pins!) ----
## JA1 = uart_tx (FPGA -> dongle RX), JA2 = uart_rx (dongle TX -> FPGA)
set_property -dict {PACKAGE_PIN Y18 IOSTANDARD LVCMOS33} [get_ports uart_tx]
set_property -dict {PACKAGE_PIN Y19 IOSTANDARD LVCMOS33 PULLUP true} [get_ports uart_rx]

## Zynq PS is unused in this PL-only design; Vivado may warn about no PS block —
## that's expected for a pure-PL bitstream.
set_property BITSTREAM.GENERAL.COMPRESS TRUE [current_design]
