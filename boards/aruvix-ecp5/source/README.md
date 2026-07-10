# Pin-source provenance

`ecp5um5g-85-cabga554-pins.csv` is the CABGA554 subset normalized from
Lattice's ECP5UM5G-85 pinout CSV, revision 1.0 dated 2016-02-23. The source CSV
was already preserved in the ULX3S hardware reference at
`/Users/rajanpanneerselvam/work/reference/ulx3s/doc/ECP5UM5G-85Pinout.csv`.

The current official download is listed as **ECP5UM5G-85 Pinout** on the
Lattice ECP5 product page:
<https://www.latticesemi.com/en/Products/FPGAandCPLD/ECP5?ActiveTab=Pin+%26+Package>

Do not edit the normalized CSV manually. Import a vendor update and regenerate
all device assets with:

```sh
python3 tools/generate_device.py --vendor-csv /path/to/ECP5UM5G-85Pinout.csv
```
