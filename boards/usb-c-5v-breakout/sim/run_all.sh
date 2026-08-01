#!/bin/sh
set -eu

NGSPICE="${NGSPICE:-ngspice}"
ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
TB_DIR="$ROOT_DIR/testbenches"
RESULTS_DIR="$ROOT_DIR/results"

mkdir -p "$RESULTS_DIR"

if ! command -v "$NGSPICE" >/dev/null 2>&1 && [ ! -x "$NGSPICE" ]; then
  echo "ngspice executable not found: $NGSPICE" >&2
  echo "Install ngspice or run with NGSPICE=/path/to/ngspice." >&2
  echo "On this machine KiCad bundles libngspice for the GUI simulator, but not the standalone CLI binary." >&2
  exit 127
fi

for tb in \
  hotplug_3a_load.cir \
  load_step_0p1_to_3a.cir \
  short_circuit.cir \
  reverse_backfeed.cir
do
  base=${tb%.cir}
  echo "Running $tb"
  (cd "$TB_DIR" && "$NGSPICE" -b "$tb") > "$RESULTS_DIR/$base.log" 2>&1
done

echo "Running independent Python behavioral cross-check"
python3 "$ROOT_DIR/simulate_power_path.py"

echo "Results written to $RESULTS_DIR"
