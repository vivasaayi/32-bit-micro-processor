# Regulator distribution DC-loss estimate

Status: resistance/voltage-drop estimate only; not thermal or current-density proof.

Assumptions: 35 um copper, 1.6 mm board, 25 um via-barrel plating,
0.40 mm via drill, and 88% regulator efficiency for the abstract loads.

| Channel | Abstract input current | Drop at 20 C | Drop at 85 C | Regulator input at 85 C |
| --- | ---: | ---: | ---: | ---: |
| 3.3 V regulator | 0.750 A | 35.8 mV | 44.9 mV | 4.955 V |
| 1.2 V regulator | 0.545 A | 35.5 mV | 44.5 mV | 4.955 V |
| 2.5 V regulator | 0.284 A | 33.6 mV | 42.2 mV | 4.958 V |

## Conservative far-branch case

This case sends the full 3 A contract current through the complete trunk
and the longest branch. It is intentionally more severe than the current
abstract load split.

| Copper temperature | Path resistance | Drop | I2R loss | Regulator input |
| --- | ---: | ---: | ---: | ---: |
| 20 C | 31.5 mOhm | 94.5 mV | 0.283 W | 4.906 V |
| 85 C | 39.5 mOhm | 118.6 mV | 0.356 W | 4.881 V |

## Interpretation

The assumed geometry has modest DC drop, but this calculation does not
predict trace temperature, connector heating, plane spreading, transient
droop, EMI, or regulator stability. Fabricator copper data, a completed
Lattice load estimate, and thermal/current-density review remain required.
