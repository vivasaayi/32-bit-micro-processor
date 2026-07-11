# Release QA

The report separates automated design evidence from tests that require
assembled hardware or an accredited lab. A clean report is permission to order
prototype first articles only; it is not USB-IF, EMC, or safety certification.

Run the complete release gate from the repository root:

```sh
python3 boards/usb-c-pd-trigger/qa/run_release_qa.py --refresh --strict
python3 boards/usb-c-pd-trigger/qa/validate_report.py
```

`--refresh` runs KiCad ERC, PCB DRC/connectivity/parity, ngspice, the semantic
board inspector, and all manufacturing exports before regenerating
`report.html` and the machine-readable evidence. On macOS, KiCad's command-line
tools may require permission to initialize their application frameworks.

Status meanings:

- `PASS`: the stated requirement is supported by the stated automated or
  documentary evidence.
- `CONDITIONAL`: the analysis is useful, but a named physical/process closure
  is still required.
- `OPEN`: no acceptable physical or certification result has been recorded.
- `FAIL`: an automated release requirement is violated; do not fabricate.

Bench results must include board serial/revision, sample count, equipment IDs
and calibration dates, test conditions, raw captures, operator/date, measured
values, deviations, and signed disposition. Replace the corresponding `OPEN`
entry only after that evidence is reviewed.
