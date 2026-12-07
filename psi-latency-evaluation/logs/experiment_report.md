# Initial Experiment Report

## Research question
Can Linux memory-pressure signals provide early warnings
of application latency spikes across different workloads?

## Experiment A: Real WSL2 baseline
- Valid recorded samples: 899
- Successful HTTP 200 responses: 899
- Median latency: 2.697 ms
- P95 latency: 5.412 ms
- P99 latency: 6.420 ms

This was a low-load HTTP baseline, not a memory-pressure test.

## Experiment B: Synthetic simulation

SYNTHETIC SIMULATION — NOT REAL KERNEL EXPERIMENT DATA
Rows generated: 5760
Training rows (workloads 0-5): 4320
Held-out test rows (workloads 6-7): 1440
Spike threshold: latency >= 8.0 ms
Prediction horizon: next 2 seconds
Test spike prevalence: 0.1208

LOGISTIC REGRESSION, probability threshold 0.5
TP=104 FP=15 FN=70 TN=1251
Precision=0.8739
Recall=0.5977
F1=0.7099
Average precision=0.7653

PSI-ONLY HEURISTIC COMPARATOR
PSI threshold=0.2003
Precision=0.1895
Recall=0.9713


## Limitations
1. Synthetic signals and latency values are not kernel measurements.
2. The real baseline did not demonstrate memory-induced latency spikes.
3. The synthetic model's metrics do not establish real-world performance.
4. A controlled real-system experiment and further validation are needed.

## Reproducibility
- Real baseline CSV: data/baseline_run1.csv
- Synthetic dataset: data/synthetic_memory_pressure.csv
- Simulation script: scripts/simulate_pipeline.py
- Simulation metrics: logs/simulation_results.txt


## Experiment C: Real-time WSL2 monitoring

- Samples recorded: 360
- Successful HTTP requests: 360/360
- Median latency: 1.984 ms
- P95 latency: 3.505 ms
- P99 latency: 3.694 ms
- Maximum latency: 19.160 ms
- Samples at or above exploratory 8 ms threshold: 1
- Maximum reported memory PSI some avg10: 0.000%

The run demonstrated real-time collection of application latency and Linux
system signals. It did not capture observable memory pressure, so it cannot
establish that memory pressure caused the isolated latency spike or validate
the early-warning model. The 8 ms threshold is exploratory.

Graphs:
- logs/realtime_latency.svg
- logs/realtime_memory_psi.svg

## Overall status

The real baseline and live monitoring are real measurements. The prediction
metrics in the synthetic simulation are synthetic and must be reported
separately. Controlled memory-pressure experiments and held-out real-workload
evaluation remain future work.

## Conclusion

This project investigates the early prediction of latency spikes associated with memory pressure in Linux across different workloads. A real-time monitoring prototype was developed to record HTTP request latency, Linux memory Pressure Stall Information (PSI), available memory, and virtual-memory statistics.

The real monitoring run recorded 360 successful HTTP responses, a median latency of 1.984 ms, and one observation at or above the exploratory 8 ms threshold. Memory PSI remained at 0.000% during the run. Therefore, this experiment demonstrates the monitoring pipeline under low-pressure conditions but does not establish prediction accuracy under actual memory pressure.

A separate synthetic simulation generated 5,760 samples and evaluated logistic regression on workloads excluded from training. It achieved an F1-score of 0.7099 and average precision of 0.7653. These metrics apply only to the synthetic dataset and cannot be interpreted as real-world prediction performance.

Future work will involve collecting controlled memory-pressure measurements, repeating experiments across diverse workloads, and evaluating the model on real held-out workloads. This will be necessary to determine whether the approach can reliably provide early warnings of memory-pressure-induced latency spikes.
