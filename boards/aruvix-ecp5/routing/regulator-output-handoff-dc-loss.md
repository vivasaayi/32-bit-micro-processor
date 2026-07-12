# Regulator output-handoff DC-loss estimate

Status: **BLOCKED** against a 2% route-drop allocation.

Assumptions: 35 um copper, 25 um via-barrel plating, 0.40 mm drill,
1.6 mm conservative full-barrel via length, three parallel source vias,
and one additional series transition via for +1V2. Plane spreading and
the existing +2V5 tree are excluded, so this is handoff-only evidence.

| Rail | Abstract load | Drop at 20 C | Drop at 85 C | 2% budget | 85 C loss | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| +3V3 | 1.000 A | 11.5 mV | 14.4 mV | 66.0 mV | 0.014 W | PASS |
| +1V2 | 2.000 A | 81.9 mV | 102.8 mV | 24.0 mV | 0.206 W | BLOCKED |
| +2V5 | 0.500 A | 16.4 mV | 20.6 mV | 50.0 mV | 0.010 W | PASS |

## Interpretation

This calculation does not predict transient droop, plane spreading,
connector heating, regulator stability, EMI, or trace temperature.

The blocked rail geometry must be shortened, widened, or replaced
with a more direct plane handoff before canonical promotion.
Blocked rails: +1V2.
