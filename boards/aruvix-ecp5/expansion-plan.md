# PMOD expansion contract

Rev A provides two standard 12-pin PMOD host sockets. Both are fixed at 3.3 V;
there is no selectable I/O voltage and no 5 V tolerance.

## Mechanical and power

- J7/J8: vertical 2x6, 2.54 mm female pin sockets.
- Pins 1-4 and 7-10 are signals.
- Pins 5 and 11 are digital ground.
- Pins 6 and 12 are the protected 3.3 V rail.
- F4/F5: Bourns `MF-PSMF050X-2`, independent 500 mA resettable protection.
- C133/C134: 10 uF local bulk bypass at each socket.

The 500 mA protection value is a fault limit, not a guaranteed simultaneous
power budget. The final Lattice power estimate and 3.3 V regulator budget must
include both expansion sockets.

## FPGA reservations

PMOD A uses the complete eight-ball Bank-4 edge group:

| PMOD pin | FPGA ball | Function |
| --- | --- | --- |
| 1 | AB26 | PB121A |
| 2 | AA26 | PB121B |
| 3 | AD26 | PB119A |
| 4 | AC26 | PB119B |
| 7 | AE25 | PB114A |
| 8 | AD25 | PB114B |
| 9 | AF25 | PB116A |
| 10 | AE26 | PB116B |

PMOD B uses eight ordinary Bank-3 balls and avoids VREF and dedicated clock
sites:

| PMOD pin | FPGA ball | Function |
| --- | --- | --- |
| 1 | L24 | PR50D |
| 2 | L25 | PR53A |
| 3 | L26 | PR53D |
| 4 | M24 | PR56D |
| 7 | M26 | PR53B |
| 8 | N23 | PR71D |
| 9 | N24 | PR56C |
| 10 | N26 | PR56A |

All 16 signals are recorded as reserved hardware assignments. They remain
absent from the generated LPF until matching `board_top` HDL ports are added.

## Electrical limits

- PMOD signals connect directly to FPGA LVCMOS33 pins without buffering.
- Do not connect 5 V logic or drive a signal while the board is unpowered.
- Add protection on the peripheral for long cables, inductive loads, or
  exposed/off-board use; the baseboard does not add signal-line ESD arrays.
- Add series resistors at the source when a specific high-edge-rate peripheral
  requires signal-integrity damping.
- Label pin 1 and both 3.3 V pins clearly on silkscreen and verify socket
  orientation before fabrication.
