# 🚦 Dhaka Signal Timing Optimizer

**Live demo:** https://heijahid.github.io/dhaka-signal-timing-optimizer/

Optimize traffic-signal timing for a mixed-traffic intersection the way
Dhaka actually moves — cars, buses, CNG auto-rickshaws, rickshaws and
motorcycles counted separately, converted to passenger car units (PCU),
then timed with Webster's method instead of guesswork.

## What it does

- **Classified-count input** per approach (vehicles/hour by type + lanes)
- **PCU conversion** with editable, clearly-labelled illustrative factors
- **Webster optimum cycle** `C0 = (1.5L + 5) / (1 − Y)` and green splits
  proportional to flow ratios `y = q/s`, respecting minimum greens
- **Degree of saturation** `x` and **Webster two-term delay** (s/PCU)
  per approach, plus demand-weighted average delay
- **1-hour second-by-second queue simulation** (max/mean queue, total delay)
- **Sensitivity sweep**: re-optimizes at 0.7×–1.3× demand so you can see
  at what growth the junction breaks (Y → 1) and timing alone stops helping
- **Oversaturation flag**: when Y ≥ 1 it says so plainly instead of
  printing a meaningless "optimum"

## Use it

**Web:** open the live demo, edit the counts, click *Optimize timing*.

**Python (no dependencies):**

```bash
python3 signal_optimizer.py                              # built-in example
python3 signal_optimizer.py examples/example_intersection.json
python3 tests/test_signal_optimizer.py                   # 8 tests
```

Example output (synthetic example intersection): optimum cycle **107 s**,
Y = 0.729, greens 24.4 / 21.5 / 23.4 / 21.9 s, x = 0.857 on every approach,
demand-weighted delay ≈ **51.9 s/PCU**. At 1.3× demand Y = 0.948 and delay
blows up — the sensitivity table shows exactly where that cliff is.

## Method & honesty

- Webster, F.V. (1958), *Traffic Signal Settings*, Road Research
  Technical Paper No. 39 — optimum cycle, proportional greens, two-term delay.
- **The example counts are synthetic**, invented to demonstrate the tool.
  They are not measured data from any real Dhaka intersection.
- PCU factors (car 1.0, bus/truck 2.5, rickshaw 1.5, CNG 0.75,
  motorcycle/bicycle 0.5) are illustrative textbook-style values, **not**
  a claimed official Bangladesh standard. Edit `PCU_FACTORS` to your study's values.
- Default saturation flow 1800 PCU/h/lane is a starting assumption —
  measure it in the field for real work.
- Queue simulation assumes uniform arrivals (no platooning from upstream
  signals), one phase per approach, no pedestrian phase, no turning-movement
  conflicts. Real design needs turning counts, pedestrian timing, and
  coordination with neighbouring signals.

## Limitations / disclaimer

Educational and screening tool only. It does not replace a traffic
engineering study, field measurement, or approval by the responsible
authority. Do not set real signal timings from this alone.

## License

MIT — see `LICENSE`.
