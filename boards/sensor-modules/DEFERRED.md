# Deferred catalog modules

Four catalog entries cannot be designed yet with the stock-assets-only rule
(no fabricated footprint geometry — every custom footprint must be verified
against the vendor drawing first).

| # | Module | Blocker | Path to unblock |
| --- | --- | --- | --- |
| 14 | UV index (LTR390) | No UV sensor in the stock KiCad libraries (LTR390, VEML6070/6075, SI1145 all absent) | Build a verified custom symbol+footprint for LTR-390UV (DFN-4 1.45×2 mm) from the Lite-On drawing, or adopt an ams part if one lands in the libraries |
| 41 | VOC index (SGP40) | No SGP40/SGP30 stock assets | Custom symbol+footprint from the Sensirion DFN-6 2.45×2.45 mm drawing; note the SCD40 module (#42) shares the Sensirion CRC-8 protocol lesson meanwhile |
| 48 | 8×8 thermal (AMG8833) | No stock assets | Custom footprint from Panasonic drawing (11.6×8 mm 8-pin module); alternatively re-scope to a socketed carrier for a common AMG8833 breakout |
| 49 | 32×24 thermal (MLX90640) | No stock assets | TO39-4 lead package — a verified custom footprint is small work; do together with #48 |

Substitutions already made elsewhere (documented in each module README):
ADXL345→ADXL343 (#16), BMP390→BMP280 (#8), BH1750→APDS-9301 (#12),
TCS34725→APDS-9251 (#13), LSM6DSO→LSM6DSM (#17), ICM-42688→ICM-20602 (#18),
AS5600→TLV493D (#20), MP34DT06→SPH0641LU4H (#27), ENS160→CCS811 (#43).
