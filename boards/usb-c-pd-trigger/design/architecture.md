# Architecture decision record — rev 0.1

## Decision

Use `HUSB238A-BB001` in autonomous GPIO mode, a mechanically interlocked
two-pole non-shorting selector, a controller-driven 40 V P-MOSFET, and a downstream
`TPS259470A` eFuse.

## Why two power switches

The HUSB238A `GATE` output is the authoritative PD-contract and controller-fault
disconnect.  The external P-MOSFET therefore prevents an unnegotiated raw VBUS
from reaching the output.  The downstream eFuse adds functions the controller
switch does not provide by itself: true output-to-input reverse blocking,
controlled inrush, active current limiting, fast short protection, thermal
protection, and independently calculated UVLO/OVLO.

At 3 A and a 5 V contract, the 100 kOhm source-to-gate resistor and 10 kOhm
series gate resistor produce approximately -4.5 V gate drive. The
P-MOSFET's applicable 15 mOhm maximum room-temperature Rds(on) is therefore
approximately 0.135 W; the 11 mOhm / 0.099 W figure applies only at -10 V gate
drive after the zener clamps higher-voltage contracts. The eFuse's 45 mOhm
maximum loss is approximately 0.405 W, for a conservative combined
room-temperature maximum of 0.540 W at the 5 V gate-drive corner. Copper,
ambient, and hot Rds(on) effects still require prototype thermal measurement.

The TVS2200's cited 28.4 V maximum clamp at 40 A is slightly above the
TPS25947's 28 V absolute-maximum input. Normal USB-PD high line is covered, but
the full cited surge point has no guaranteed downstream margin. This is a
deliberate CONDITIONAL result: surge/ESD captures must close it, or the clamp
architecture must be revised before product release.

## eFuse fault-output voltage domain

TPS259470A `FLT` is an open-drain pin with a 5 V recommended and 6.5 V absolute
maximum. It must not be pulled up directly to the selectable 5-20 V output with
the legacy low-value LED network. `R16`, `R21`, and `D7` therefore remain on the
PCB only as mandatory DNP footprints for rev 0.1. `EFUSE_FLT_N` is available on
the optional status header for debug with an external pull-up of 5 V or less.

## Selector safety argument

HUSB238A's resistor codes are monotonic, but `SNK_VSET` open is the 28 V code
(factory-capped to 20 V for the chosen variant).  A single-pole selector can
therefore create a dangerous high-voltage request while changing positions.

The second pole connects `EN_N` to ground in every detent. The frozen Grayhill
`56A36-01-2-05N` is explicitly specified as non-shorting; it opens both poles
during transition, allowing the controller's internal
pull-up to disable the HUSB238A and release `GATE`.  HUSB238A reinitializes when
the second pole reconnects, sampling the stable voltage-resistor contact before
it establishes a new contract.  Qualification requires continuity and timing
tests on the exact switch/harness lot in both rotation directions.

## Unsupported PDO behavior

The selected voltage is a maximum target.  In GPIO mode HUSB238A searches
source PDOs from highest voltage downward for a PDO whose voltage is no greater
than the target and whose current is at least the 3 A target.  A lower PDO may
therefore be chosen.  The module intentionally exposes an analog output-sense
node and test points rather than representing the selector label as measured
truth.

## Excluded functions

- USB data pass-through.
- PPS, AVS, and EPR operation.
- 5 A contracts or cable e-marker emulation.
- USB-IF logo/certification claims.
- Mains input or isolation.
- Automatic digital display of the actual PDO.

## Prototype release boundary

CAD and analytical checks can qualify the design for prototype fabrication,
but not for product or safety certification.  The release report carries a
bench matrix for attach orientation, every selector position, unsupported PDOs,
hot switching, cable detach, short circuit, reverse backfeed, inrush, thermal
soak, ESD/surge, and assembly inspection.
