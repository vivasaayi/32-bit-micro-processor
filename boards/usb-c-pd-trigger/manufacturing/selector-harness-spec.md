# Selector and output harness specification — rev 0.1

## Fail-safe selector harness

Frozen switch: Grayhill `56A36-01-2-05N`, two poles, five positions,
non-shorting (break-before-make). Board connector J2 is JST
`SM12B-SRSS-TB(LF)(SN)`.

The harness must implement this continuity matrix; switch terminal numbers are
not assumed by the PCB design.

| Detent | J2 VSET common pin 1 connects only to | J2 EN common pin 2 connects only to |
| ---: | ---: | ---: |
| 5 V | pin 3 | pin 4 (GND) |
| 9 V | pin 5 | pin 6 (GND) |
| 12 V | pin 7 | pin 8 (GND) |
| 15 V | pin 9 | pin 10 (GND) |
| 20 V | pin 11 | pin 12 (GND) |

Between every adjacent pair of detents, both common poles must be open. There
must never be continuity from either common to two throws at once. Verify this
in both rotation directions on 100% of prototype harnesses before connecting
the harness to a populated board.

Recommended mating hardware for J2: JST `SHR-12V-S-B` housing and contacts
approved by JST for the selected wire gauge. The selector carries only logic
strap current; do not route VBUS through this harness.

## Full-load output harness

J4 pin 1 is `VOUT`; J4 pin 2 is `GND`. J4 is Molex `43650-0210`.
Use `43645-0200` mating housing with two correctly tooled female Micro-Fit 3.0
contacts. Use 18-20 AWG stranded copper wire for a 3 A harness. Verify polarity,
crimp pull force, and end-to-end resistance before connecting a load.

The optional J5 breadboard header is limited to 0.5 A total. Never pass the
3 A qualification load through J5 or a solderless breadboard.

