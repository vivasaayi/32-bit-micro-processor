# Clock contract

Rev A has independent system and SERDES reference oscillators. Neither clock
is sourced from the FT2232H bridge.

## System clock

- Y3: SiTime `SIT1602BI-22-33E-25.000000`, 25 MHz, 3.3 V LVCMOS,
  2.5 x 2.0 mm four-pad package.
- FB8, C116, and C117 create the local `SYS_CLK_3V3_FILT` rail.
- Y3 output passes through R62, 33 ohm, before becoming `CLK_25MHZ`.
- `CLK_25MHZ` terminates at U1 ball A2, function `ULC_GPLL1T_IN`.
- Y3 output-enable is tied to its filtered supply so the system clock starts
  whenever 3.3 V is valid.

Place R62 beside Y3. Route from R62 directly to A2 without a test point,
branch, or long via stub. The generated LPF assigns `clk_25mhz` to A2 as
LVCMOS33 with a 25 MHz frequency constraint.

The generated minimum-boot phase-1 trial completes the Y3-to-R62 and
R62-to-A2 connections using 0.20 mm traces and two layer transitions. Its
clearance and connectivity checks pass; return-path, edge-rate, and canonical
layout review remain sign-off gates.

## SERDES reference

- Y1: SiTime `SIT9121AI-2B3-25S125.000000`, 125 MHz, 2.5 V LVDS.
- FB7, C100, and C101 create the local `SERDES_CLK_2V5_FILT` rail.
- Y1 outputs connect directly to `SERDES_REFCLK_P/N` and U1 balls AF12/AF13.
- DCU0 must enable its internal 100 ohm reference-clock termination.

Route the reference clock as a 100 ohm differential pair without probing
stubs. Keep the oscillator, bypass capacitor, and FPGA reference inputs in one
compact placement region.

## Sign-off gates

- Verify both oscillator land patterns against current manufacturer drawings.
- Confirm the SiT1602 output drive option against the routed trace impedance.
- Confirm DCU0 reference-clock termination in the first loopback bitstream.
- Measure both filtered rails and clock outputs during prototype bring-up.
