# BOM release notes

`usb-c-5v-breakout-bom.csv` is the schematic-derived engineering BOM.
`qualified-bom.csv` adds proposed orderable part numbers and two assembly
variants:

- `Core_SMT`: reflow-populates the electrical core and leaves `J2`, `J3`, and
  `J4` unpopulated for manual installation after assembly.
- `Full_Mixed_Tech`: populates all connectors and requires a supplier that can
  perform wave, selective, or manual through-hole soldering after SMT reflow.

Rows marked `VERIFIED` were checked against the named manufacturer's current
product information during the 2026-07-10 review. Rows marked `PROVISIONAL`
are electrically qualified by value/package but the exact MPN must be confirmed
for stock, lifecycle, temperature range, reflow compatibility, and preferred
supplier before a purchase order is released.

Test points and mounting holes are intentionally excluded from the assembly
BOM and pick-and-place file.
