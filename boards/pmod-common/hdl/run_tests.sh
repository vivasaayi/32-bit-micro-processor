#!/bin/sh
# Run every self-checking testbench (tb_*.v) under Icarus Verilog, then
# yosys-synthesize every core for ECP5 as a lint/synthesizability gate.
# A testbench passes iff vvp exits 0 AND prints a line starting "PASS".
set -u
cd "$(dirname "$0")"
fails=0; total=0
for tb in tb_*.v; do
  [ -e "$tb" ] || continue
  total=$((total+1))
  name=${tb%.v}
  core=${name#tb_}
  if ! iverilog -g2005 -o "/tmp/$name.vvp" "$tb" "$core.v" 2>"/tmp/$name.log"; then
    echo "FAIL(compile) $name"; sed 's/^/    /' "/tmp/$name.log"; fails=$((fails+1)); continue
  fi
  if vvp "/tmp/$name.vvp" >"/tmp/$name.out" 2>&1 && grep -q "^PASS" "/tmp/$name.out"; then
    echo "PASS $name"
  else
    echo "FAIL(sim) $name"; tail -5 "/tmp/$name.out" | sed 's/^/    /'; fails=$((fails+1))
  fi
done
for core in *.v; do
  case "$core" in tb_*) continue;; esac
  total=$((total+1))
  if yosys -q -p "read_verilog $core; synth_ecp5 -noflatten" >"/tmp/synth_$core.log" 2>&1; then
    echo "PASS synth:$core"
  else
    echo "FAIL(synth) $core"; tail -5 "/tmp/synth_$core.log" | sed 's/^/    /'; fails=$((fails+1))
  fi
done
echo "----"
echo "$((total-fails))/$total checks passed"
[ "$fails" -eq 0 ]
