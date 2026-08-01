# Multi-rail hardware QA

`run_preflight.py` is the repeatable design-assurance entry point. It maps the
software-testing vocabulary to hardware evidence:

- Unit tests: strap ratios, feedback corners, capacitance windows, power and
  copper arithmetic, exact footprint geometry, and critical pin/net maps.
- Integration tests: KiCad ERC, PCB DRC, unconnected-item detection,
  schematic/PCB parity, UUID-independent regenerated-board comparison,
  ngspice protected-bus behavior, BOM/centroid parity, and package checksums.
- Presentation tests: schematic PDF, front assembly PDF, top SVG, and the HTML
  report. PDFs were raster-inspected after generation.
- Hardware-in-the-loop tests: the bench matrix in the report. These remain
  `OPEN` until prototype measurements are attached.
- Certification: USB-IF, EMC, safety, and environmental evidence from the
  appropriate external organizations. KiCad and simulation cannot close it.

## Run

From the repository root, with KiCad closed if you intend to regenerate the
production PCB:

```sh
python3 boards/usb-c-multi-rail-power/manufacturing/generate_outputs.py
python3 boards/usb-c-multi-rail-power/qa/run_preflight.py
```

The preflight writes:

- `report.html` - human-readable design/architecture/QA review.
- `evidence/preflight-results.json` - machine-readable status matrix.
- `evidence/erc.json` and `evidence/drc.json` - native KiCad reports.
- `evidence/board-manifest.json` - UUID-independent placement/routing/net data.
- `evidence/ngspice.log` - behavioral measurements.

## Status meanings

- `PASS`: deterministic automated acceptance criterion met.
- `CONDITIONAL`: analytical result passes only if the named component/vendor or
  thermal assumption is confirmed.
- `OPEN`: physical bench or accredited compliance evidence is required.
- `FAIL`: an automated acceptance criterion is not met.

The command exits nonzero only for `FAIL`. `CONDITIONAL` and `OPEN` are not
silenced; they remain release gates in the HTML report.
