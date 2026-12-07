#!/usr/bin/env python3
import csv
import os
import time
import threading
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path.home() / "memory-latency-research"
OUT = ROOT / "data" / "baseline.csv"
DURATION_SECONDS = 180
INTERVAL_SECONDS = 0.2
URL = "http://127.0.0.1:8765/"

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"baseline-ok\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()

def read_psi(path, metric):
    try:
        with open(path) as f:
            for line in f:
                parts = line.split()
                if parts and parts[0] == metric:
                    fields = dict(item.split("=", 1)
                                  for item in parts[1:] if "=" in item)
                    return fields.get("avg10", ""), fields.get("total", "")
    except (OSError, PermissionError):
        pass
    return "", ""

def read_kv_file(path, wanted):
    result = {key: "" for key in wanted}
    try:
        with open(path) as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2 and parts[0].rstrip(":") in result:
                    result[parts[0].rstrip(":")] = parts[1]
    except (OSError, PermissionError):
        pass
    return result

fields = [
    "timestamp_utc", "elapsed_s", "latency_ms", "http_status",
    "mem_psi_some_avg10", "mem_psi_some_total_us",
    "mem_psi_full_avg10", "mem_psi_full_total_us",
    "cpu_psi_some_avg10", "cpu_psi_some_total_us",
    "io_psi_some_avg10", "io_psi_some_total_us",
    "mem_available_kb", "pgmajfault", "pswpin", "pswpout",
]

vm_keys = ["pgmajfault", "pswpin", "pswpout"]
start = time.monotonic()
deadline = start + DURATION_SECONDS
ROOT.joinpath("data").mkdir(parents=True, exist_ok=True)

try:
    with OUT.open("w", newline="", buffering=1) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        while time.monotonic() < deadline:
            tick = time.monotonic()
            row = {key: "" for key in fields}
            row["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
            row["elapsed_s"] = round(tick - start, 3)

            req_start = time.perf_counter()
            try:
                with urllib.request.urlopen(URL, timeout=2) as response:
                    response.read()
                    row["http_status"] = response.status
            except Exception as exc:
                row["http_status"] = "ERROR:" + type(exc).__name__
            row["latency_ms"] = round(
                (time.perf_counter() - req_start) * 1000, 3
            )

            row["mem_psi_some_avg10"], row["mem_psi_some_total_us"] = \
                read_psi("/proc/pressure/memory", "some")
            row["mem_psi_full_avg10"], row["mem_psi_full_total_us"] = \
                read_psi("/proc/pressure/memory", "full")
            row["cpu_psi_some_avg10"], row["cpu_psi_some_total_us"] = \
                read_psi("/proc/pressure/cpu", "some")
            row["io_psi_some_avg10"], row["io_psi_some_total_us"] = \
                read_psi("/proc/pressure/io", "some")

            mem = read_kv_file("/proc/meminfo", ["MemAvailable"])
            row["mem_available_kb"] = mem["MemAvailable"]

            vm = read_kv_file("/proc/vmstat", vm_keys)
            row.update(vm)
            writer.writerow(row)

            remaining = INTERVAL_SECONDS - (time.monotonic() - tick)
            if remaining > 0:
                time.sleep(remaining)
finally:
    server.shutdown()
    server.server_close()

print(f"Baseline saved to: {OUT}")
print("Duration target: 180 seconds")
