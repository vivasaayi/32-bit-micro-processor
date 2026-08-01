# Prototype-0 simulations

These simulations are pre-layout learning and regression tools. They do not
replace vendor models, Lattice Power Calculator output, oscilloscope results,
or post-layout SI/PDN analysis.

## Power-tree smoke test

`power-tree-smoke.cir` is an intentionally abstract system-level model of the
5 V protected input, 3.3 V-first sequencing, and enabled 1.2 V/2.5 V rails. It
checks topology-level expectations:

- no regulated rail rises before protected 5 V is present;
- 3.3 V reaches its threshold before 1.2 V and 2.5 V start;
- all four rails rise monotonically and reach their nominal windows;
- the assumed P0-B static loads stay below the 5 V / 3 A contract.

Run it with:

```sh
python3 simulation/run_power_tree_smoke.py
```

The model uses behavioral sources and lumped output impedance. It is not valid
for TPS62A03 loop stability, switch-node waveforms, ripple, EMI, soft-start
tolerance, short-circuit behavior, or thermal sign-off. Those cases require the
current TI model and the placed PCB parasitics.

Generated waveforms are written under `simulation/results/` and are ignored by
Git. The deterministic summary is committed as `power-tree-smoke-report.md`.
