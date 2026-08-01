#!/usr/bin/env bash
# Render a 3D product shot of every laid-out board for the websites.
#
#   web/tools/render_boards.sh            # render boards missing/stale images
#   web/tools/render_boards.sh --force    # re-render everything
#
# Output: web/assets/renders/<board-id>.png — transparent-background PNGs, so
# the same image works on both the light and dark site themes.
#
# These images are COMMITTED to the repo on purpose. The websites are built on
# Cloudflare Pages, which has Node but no KiCad, so renders cannot be generated
# at deploy time. Run this locally after changing a layout.
#
# Rendering is incremental: a board is skipped when its PNG is newer than its
# .kicad_pcb, so a normal run costs nothing.
set -euo pipefail

CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="$ROOT/web/assets/renders"
cd "$ROOT"

[ -x "$CLI" ] || { echo "ERROR kicad-cli not found at $CLI" >&2; exit 2; }
mkdir -p "$OUT"

force=0
[ "${1:-}" = "--force" ] && force=1

rendered=0; skipped=0; failed=0

render_one() {
  local pcb="$1" id="$2" png="$OUT/$2.png"

  if [ "$force" -eq 0 ] && [ -f "$png" ] && [ "$png" -nt "$pcb" ]; then
    skipped=$((skipped + 1)); return 0
  fi

  # --perspective + a slight isometric rotation reads as a product photo rather
  # than a CAD screenshot. --zoom 0.72 keeps tall through-hole headers inside
  # the frame; at the default zoom they are clipped.
  if $CLI pcb render \
      --side top --width 800 --height 600 \
      --quality high --perspective \
      --rotate '-25,0,-18' --zoom 0.72 \
      --background transparent \
      -o "$png" "$pcb" >/dev/null 2>&1 && [ -s "$png" ]; then
    rendered=$((rendered + 1))
    printf '  rendered %s\n' "$id"
  else
    failed=$((failed + 1))
    printf '  FAILED   %s\n' "$id" >&2
    rm -f "$png"
  fi
}

for line in sensor-modules actuator-modules io-modules comms-modules lab-modules; do
  for dir in "boards/$line"/*/; do
    [ -d "$dir" ] || continue
    id="$(basename "$dir")"
    [ "$id" = "common" ] && continue
    pcb="$(find "$dir" -maxdepth 1 -name '*.kicad_pcb' | head -1)"
    [ -n "$pcb" ] || continue
    # Skip placeholder PCBs that hold no real layout.
    [ "$(stat -f%z "$pcb")" -gt 5000 ] || continue
    render_one "$pcb" "$id"
  done
done

for name in usb-c-5v-breakout usb-c-pd-trigger usb-c-multi-rail-power \
            battery-power-input robot-power-dist; do
  dir="boards/$name"
  [ -d "$dir" ] || continue
  pcb="$(find "$dir" -maxdepth 1 -name '*.kicad_pcb' | head -1)"
  [ -n "$pcb" ] || continue
  [ "$(stat -f%z "$pcb")" -gt 5000 ] || continue
  render_one "$pcb" "$name"
done

echo "----"
echo "rendered: $rendered, up-to-date: $skipped, failed: $failed"
echo "total images: $(find "$OUT" -name '*.png' | wc -l | tr -d ' ')  ($(du -sh "$OUT" | cut -f1))"
exit $failed
