import csv, math, random
from pathlib import Path

ROOT = Path.home() / "memory-latency-research"
random.seed(42)

rows = []
workloads = 8
runs_per_workload = 3
seconds_per_run = 240
spike_limit_ms = 8.0
horizon = 2

# Synthetic workloads with different pressure characteristics.
for w in range(workloads):
    for run in range(runs_per_workload):
        rng = random.Random(1000 + w * 100 + run)
        pressure = 0.05
        latencies, signals = [], []

        for t in range(seconds_per_run):
            pressure *= 0.94
            if rng.random() < 0.025 + w * 0.004:
                pressure += rng.uniform(0.25, 0.65)
            pressure = min(1.5, pressure)

            psi = max(0, pressure - 0.12) * (4.0 + w * 0.12)
            psi = max(0, psi + rng.gauss(0, 0.025))

            used_proxy = min(1.0, max(
                0.0, 0.30 + pressure * 0.43 + rng.gauss(0, 0.025)
            ))
            reclaim = max(0, pressure * 5 + rng.gauss(0, 0.3))
            swap = max(0, (pressure - 0.65) * 4 + rng.gauss(0, 0.08))

            latency = (
                2.7 + max(0, pressure - 0.58) * (19 + w * 0.5)
                + rng.gauss(0, 0.65)
            )
            latency = max(0.5, latency)

            signals.append((psi, used_proxy, reclaim, swap))
            latencies.append(latency)

        for t in range(seconds_per_run):
            future = latencies[t+1:min(t+1+horizon+1, seconds_per_run)]
            label = int(any(x >= spike_limit_ms for x in future))
            psi, used, reclaim, swap = signals[t]
            previous_latency = latencies[max(0, t-1)]

            rows.append({
                "workload": w, "run": run, "second": t,
                "psi_some_simulated": round(psi, 5),
                "memory_used_proxy": round(used, 5),
                "reclaim_proxy": round(reclaim, 5),
                "swap_proxy": round(swap, 5),
                "previous_latency_ms": round(previous_latency, 4),
                "latency_ms_simulated": round(latencies[t], 4),
                "spike_within_2s": label,
            })

data_path = ROOT / "data/synthetic_memory_pressure.csv"
with data_path.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

# Hold out entire workload types 6 and 7 from training.
features = [
    "psi_some_simulated", "memory_used_proxy",
    "reclaim_proxy", "swap_proxy", "previous_latency_ms"
]
train = [r for r in rows if r["workload"] < 6]
test = [r for r in rows if r["workload"] >= 6]

means = [sum(float(r[k]) for r in train) / len(train) for k in features]
stds = []
for j, k in enumerate(features):
    variance = sum((float(r[k]) - means[j])**2 for r in train) / len(train)
    stds.append(max(math.sqrt(variance), 1e-8))

def vector(r):
    return [(float(r[k]) - means[j]) / stds[j]
            for j, k in enumerate(features)]

def sigmoid(z):
    z = max(-30, min(30, z))
    return 1 / (1 + math.exp(-z))

# Logistic regression trained with batch gradient descent.
weights = [0.0] * (len(features) + 1)
for epoch in range(180):
    grads = [0.0] * len(weights)
    for r in train:
        x = [1.0] + vector(r)
        y = int(r["spike_within_2s"])
        p = sigmoid(sum(a*b for a, b in zip(weights, x)))
        for j in range(len(weights)):
            grads[j] += (p-y) * x[j]
    rate = 0.08
    for j in range(len(weights)):
        regularization = 0 if j == 0 else 0.002 * weights[j]
        weights[j] -= rate * (grads[j] / len(train) + regularization)

def predict(r):
    x = [1.0] + vector(r)
    return sigmoid(sum(a*b for a, b in zip(weights, x)))

probs = [predict(r) for r in test]
actual = [int(r["spike_within_2s"]) for r in test]
pred = [int(p >= 0.5) for p in probs]

tp = sum(y == 1 and p == 1 for y, p in zip(actual, pred))
fp = sum(y == 0 and p == 1 for y, p in zip(actual, pred))
fn = sum(y == 1 and p == 0 for y, p in zip(actual, pred))
tn = sum(y == 0 and p == 0 for y, p in zip(actual, pred))
precision = tp / (tp+fp) if tp+fp else 0
recall = tp / (tp+fn) if tp+fn else 0
f1 = 2*precision*recall/(precision+recall) if precision+recall else 0

# Average precision (ranking-based PR summary).
ranked = sorted(zip(probs, actual), reverse=True)
positives = sum(actual)
ap, seen_pos, seen = 0.0, 0, 0
for _, y in ranked:
    seen += 1
    if y:
        seen_pos += 1
        ap += seen_pos / seen
ap = ap / positives if positives else 0

# Simple PSI-only threshold comparator, using training-set median PSI.
psi_values = sorted(float(r["psi_some_simulated"]) for r in train)
psi_threshold = psi_values[len(psi_values)//2]
heuristic = [int(float(r["psi_some_simulated"]) >= psi_threshold) for r in test]
h_tp = sum(y == 1 and p == 1 for y, p in zip(actual, heuristic))
h_fp = sum(y == 0 and p == 1 for y, p in zip(actual, heuristic))
h_fn = sum(y == 1 and p == 0 for y, p in zip(actual, heuristic))
h_precision = h_tp/(h_tp+h_fp) if h_tp+h_fp else 0
h_recall = h_tp/(h_tp+h_fn) if h_tp+h_fn else 0

out = ROOT / "logs/simulation_results.txt"
with out.open("w") as f:
    f.write("SYNTHETIC SIMULATION — NOT REAL KERNEL EXPERIMENT DATA\n")
    f.write(f"Rows generated: {len(rows)}\n")
    f.write(f"Training rows (workloads 0-5): {len(train)}\n")
    f.write(f"Held-out test rows (workloads 6-7): {len(test)}\n")
    f.write(f"Spike threshold: latency >= {spike_limit_ms} ms\n")
    f.write(f"Prediction horizon: next {horizon} seconds\n")
    f.write(f"Test spike prevalence: {sum(actual)/len(actual):.4f}\n")
    f.write("\nLOGISTIC REGRESSION, probability threshold 0.5\n")
    f.write(f"TP={tp} FP={fp} FN={fn} TN={tn}\n")
    f.write(f"Precision={precision:.4f}\nRecall={recall:.4f}\n")
    f.write(f"F1={f1:.4f}\nAverage precision={ap:.4f}\n")
    f.write("\nPSI-ONLY HEURISTIC COMPARATOR\n")
    f.write(f"PSI threshold={psi_threshold:.4f}\n")
    f.write(f"Precision={h_precision:.4f}\nRecall={h_recall:.4f}\n")

print("SIMULATION COMPLETE")
print("Synthetic dataset:", data_path)
print("Evaluation report:", out)
print("Rows:", len(rows))
print("Training workloads: 0-5")
print("Held-out workloads: 6-7")
print("IMPORTANT: All generated signals and latencies are synthetic.")
print()
print(out.read_text())
