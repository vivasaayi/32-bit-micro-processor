# AruviX on PYNQ-Z2 — pin constraints (xc7z020clg400-1).
#
# LED/button/PMOD pins below are from the OFFICIAL PYNQ-Z2 base.xdc
# (github.com/Xilinx/PYNQ boards/Pynq-Z2) — verified, not guessed.
#
# !!! OPEN QUESTION (resolve before building): the PL CLOCK SOURCE.
# On Zynq the PL is frequently clocked by the Processing System (FCLK_CLK0),
# not a board oscillator — the Z2 base design uses the PS. A pure-PL AruviX
# design needs either:
#   (a) a dedicated PL oscillator pin, if the Z2 routes one (Z1 uses H16 @125MHz;
#       CONFIRM the Z2 has an equivalent external PL clock before relying on it), OR
#   (b) instantiate the Zynq PS block just to source FCLK_CLK0 into the PL
#       (small block design; then clk_125 comes from the PS, not a pin).
# Until confirmed, the clock line below is a PLACEHOLDER — do not flash as-is.

## ---- PL clock — PLACEHOLDER, CONFIRM SOURCE (see note above) ----
# set_property -dict {PACKAGE_PIN H16 IOSTANDARD LVCMOS33} [get_ports clk_125]
# create_clock -period 8.000 -name sys_clk_pin [get_ports clk_125]

## ---- 4 user LEDs (LD0..LD3) — confirmed ----
set_property -dict {PACKAGE_PIN R14 IOSTANDARD LVCMOS33} [get_ports {led[0]}]
set_property -dict {PACKAGE_PIN P14 IOSTANDARD LVCMOS33} [get_ports {led[1]}]
set_property -dict {PACKAGE_PIN N16 IOSTANDARD LVCMOS33} [get_ports {led[2]}]
set_property -dict {PACKAGE_PIN M14 IOSTANDARD LVCMOS33} [get_ports {led[3]}]

## ---- BTN0 as user reset (active high) — confirmed ----
set_property -dict {PACKAGE_PIN D19 IOSTANDARD LVCMOS33} [get_ports btn_reset]

## ---- AruviOS UART console on PMOD A (JA) — confirmed pins ----
## JA1 = Y18 (uart_tx, FPGA->dongle RX), JA2 = Y19 (uart_rx, dongle TX->FPGA)
set_property -dict {PACKAGE_PIN Y18 IOSTANDARD LVCMOS33} [get_ports uart_tx]
set_property -dict {PACKAGE_PIN Y19 IOSTANDARD LVCMOS33 PULLUP true} [get_ports uart_rx]

## Reference (from PYNQ-Z2 base.xdc, for later peripherals):
##   buttons  BTN0-3   D19 D20 L20 L19
##   PMOD A   JA1-4    Y18 Y19 Y16 Y17 ; JA7-10  U18 U19 W18 W19
##   PMOD B   JB1-4    W14 Y14 T11 T10 ; JB7-10  V16 W16 V12 W13
##   HDMI out (TMDS_33): clk L16/L17 ; HDMI in: clk N18/P19  (for future video port)
set_property BITSTREAM.GENERAL.COMPRESS TRUE [current_design]
