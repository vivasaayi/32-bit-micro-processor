# P0 power-tree smoke-test report

Result: **PASS**.

| Node | Final voltage | 90% crossing |
| --- | ---: | ---: |
| p5 | 4.9841 V | 1.000 ms |
| v3 | 3.2654 V | 1.005 ms |
| v12 | 1.1520 V | 2.685 ms |
| v25 | 2.4802 V | 2.685 ms |

Abstract P0-B static input estimate: 1.780 A at 5 V,
using 88% conversion efficiency.

This behavioral simulation verifies only rail ordering and static-budget
sanity. It is not TPS62A03 stability, ripple, EMI, fault, or thermal evidence.
