# Regulator output-handoff DC-loss estimate

Status: **PASS** against a 2% route-drop allocation.

Assumptions: 35 um copper, 25 um via-barrel plating, 0.40 mm drill,
1.6 mm conservative full-barrel via length, three parallel source vias,
and any series transition vias listed by the route generator.
via-field constrictions are excluded; +1V2 uses a conservative 2.4 mm
effective width inside its larger filled In2.Cu corridor. Plane spreading and
the existing +2V5 tree are excluded, so this is handoff-only evidence.

| Rail | Abstract load | Drop at 20 C | Drop at 85 C | 2% budget | 85 C loss | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| +3V3 | 1.000 A | 11.5 mV | 14.4 mV | 66.0 mV | 0.014 W | PASS |
| +1V2 | 2.000 A | 18.0 mV | 22.7 mV | 24.0 mV | 0.045 W | PASS |
| +2V5 | 0.500 A | 16.4 mV | 20.6 mV | 50.0 mV | 0.010 W | PASS |

## Interpretation

This calculation does not predict transient droop, plane spreading,
connector heating, regulator stability, EMI, or trace temperature.
