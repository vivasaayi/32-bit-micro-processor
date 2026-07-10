# Primary references

Vendor PDFs are not committed. The links and the exact design facts taken from
them are recorded here so the schematic can be reviewed against current source
documents.

## Lattice device documents

- CertusPro-NX family data sheet, FPGA-DS-02086-2.5, May 2026:
  <https://www.latticesemi.com/view_document?document_id=53126>
- CertusPro-NX hardware checklist, FPGA-TN-02255-1.7, December 2025:
  <https://www.latticesemi.com/view_document?document_id=53255>
- CertusPro-NX 100K pinout, FPGA-SC-02022-1.0:
  <https://www.latticesemi.com/view_document?document_id=53312>
- Lattice package diagrams, FPGA-DS-02053-8.7, April 2026:
  <https://www.latticesemi.com/view_document?document_id=213>
- PCB layout recommendations for BGA packages, FPGA-TN-02024-5.6:
  <https://www.latticesemi.com/view_document?document_id=671>
- sysCONFIG user guide for Nexus, FPGA-TN-02099:
  <https://www.latticesemi.com/en/Products/FPGAandCPLD/CertusPro-NX>
- CertusPro-NX SoM user guide and schematics, FPGA-EB-02080-0.80:
  <https://www.latticesemi.com/view_document?document_id=55092>

## Facts used in this baseline

- BBG484 option 2 is the CertusPro-NX package drawing: 19.0 mm body, 22x22
  fully populated ball grid, 0.8 mm pitch, 0.45-0.55 mm ball diameter.
- Lattice recommends a 0.40 mm PCB solder-mask opening for 484-ball BBG/caBGA.
- The 484-ball layout example uses six layers, 0.10 mm trace/space, 0.40 mm
  escape-via pads, 0.254 mm drills, and filled/planarized via-in-pad.
- Core voltage is 1.0 V. Auxiliary voltage is 1.8 V. Wide-range banks
  0/1/2/6/7 support 3.3 V; high-performance banks 3/4/5 do not.
- There is no mandatory power-up sequence, but supplies must rise monotonically
  and be valid before configuration completes.
- The JTAG and sysCONFIG pull resistor values in the board README come directly
  from tables 6.1 and 6.2 of the hardware checklist.

## Functional reference

- Local ULX3S checkout: `/Users/rajanpanneerselvam/work/reference/ulx3s`
- Upstream project: <https://github.com/emard/ulx3s>
- Local license copy:
  `/Users/rajanpanneerselvam/work/reference/ulx3s/LICENSE.md`

The ULX3S topology informs the feature set. CertusPro-NX power, configuration,
I/O banking, and package treatment come from the Lattice documents above.

## Selected memory and procurement

- Alliance Memory AS4C16M16SA product page:
  <https://www.alliancememory.com/as4c16m16sa/>
- DigiKey AS4C16M16SA-6TIN snapshot:
  <https://www.digikey.com/en/products/detail/alliance-memory-inc/AS4C16M16SA-6TIN/5214129>
- Mouser LFCPNX-100-9BBG484C snapshot:
  <https://www.mouser.com/ProductDetail/Lattice/LFCPNX-100-9BBG484C>
- Lattice Radiant software and license matrix:
  <https://www.latticesemi.com/Products/DesignSoftwareAndIP/FPGAandLDS/Radiant>
