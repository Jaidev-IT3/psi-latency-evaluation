# Pitfalls in Evaluating Early Warning of Memory-Induced Latency Spikes on Linux

Code, data and manuscript for: *Pitfalls in Evaluating Early Warning of Memory-Induced Latency Spikes on Linux: Warm-Up Artifacts, Quiet-Host Baselines, and Weak Comparators* (M Jaidev, Eliganti Ramalakshmi).

This work does **not** claim that PSI predicts latency. The real runs contain no memory pressure (memory PSI stayed at 0.00%). The simulated results illustrate evaluation practice only.

## Layout

| Folder | Contents |
|---|---|
| `scripts/` | `baseline.py`, `realtime_monitor.py` (monitors); `simulate_pipeline.py` (synthetic pipeline); `paper_analysis.py` (real-data statistics and synthetic baseline comparison) |
| `data/` | **Measured:** `baseline_run1.csv`, `baseline_run2.csv`, `baseline_run3.csv`, `realtime_run1.csv`. **Simulated:** `synthetic_memory_pressure.csv` |
| `logs/` | `simulation_results.txt`, `realtime_analysis.txt`, `experiment_report.md` |
| `figures/` | Fig. 1 (measured) and Fig. 2 (simulated) |
| `manuscript/` | Paper as PDF and Word |

## Measured vs simulated

- Everything under `data/` named `baseline_run*` or `realtime_run*` was measured on one WSL2 host on 22–23 October 2026.
- `synthetic_memory_pressure.csv` and all of Tables 4–5 and Fig. 2 are simulated. No value in them is a kernel measurement.

## Running

See the header comment of each script for its arguments. The real-data statistics and the synthetic comparison are produced by `scripts/paper_analysis.py`.

## License

MIT (see `LICENSE`).
