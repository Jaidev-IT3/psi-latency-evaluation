import csv
import time
import urllib.request
import threading
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

ROOT = Path.home() / "memory-latency-research"
OUTPUT = ROOT / "data" / "realtime_run1.csv"
DURATION = 180
INTERVAL = 0.5

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"OK"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass

def psi(resource, kind="some"):
    try:
        for line in Path(f"/proc/pressure/{resource}").read_text().splitlines():
            parts = line.split()
            if parts[0] == kind:
                vals = dict(x.split("=") for x in parts[1:])
                return float(vals.get("avg10", 0)), int(vals.get("total", 0))
    except (OSError, ValueError, IndexError):
        pass
    return 0.0, 0

def read_meminfo(key):
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith(key + ":"):
                return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return 0

def vmstat(key):
    try:
        for line in Path("/proc/vmstat").read_text().splitlines():
            parts = line.split()
            if parts[0] == key:
                return int(parts[1])
    except (OSError, ValueError, IndexError):
        pass
    return 0

def main():
    server = HTTPServer(("127.0.0.1", 8766), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    fields = [
        "timestamp_utc", "elapsed_s", "latency_ms", "http_status",
        "memory_psi_some_avg10", "memory_psi_some_total_us",
        "memory_psi_full_avg10", "memory_psi_full_total_us",
        "cpu_psi_some_avg10", "memory_available_kb",
        "pgmajfault", "pswpin", "pswpout"
    ]

    start = time.monotonic()
    count = 0
    print("Monitoring real Linux signals for up to 180 seconds.")
    print("No artificial memory pressure will be created.")

    try:
        with OUTPUT.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            f.flush()

            while time.monotonic() - start < DURATION:
                tick = time.monotonic()
                mem_some, mem_total = psi("memory", "some")
                mem_full, full_total = psi("memory", "full")
                cpu_some, _ = psi("cpu", "some")

                begin = time.perf_counter()
                try:
                    with urllib.request.urlopen(
                        "http://127.0.0.1:8766/", timeout=2
                    ) as response:
                        status = response.status
                        response.read()
                    latency = round((time.perf_counter() - begin) * 1000, 3)
                except Exception:
                    status, latency = 0, -1

                row = {
                    "timestamp_utc": time.strftime(
                        "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
                    ),
                    "elapsed_s": round(tick - start, 2),
                    "latency_ms": latency,
                    "http_status": status,
                    "memory_psi_some_avg10": mem_some,
                    "memory_psi_some_total_us": mem_total,
                    "memory_psi_full_avg10": mem_full,
                    "memory_psi_full_total_us": full_total,
                    "cpu_psi_some_avg10": cpu_some,
                    "memory_available_kb": read_meminfo("MemAvailable"),
                    "pgmajfault": vmstat("pgmajfault"),
                    "pswpin": vmstat("pswpin"),
                    "pswpout": vmstat("pswpout"),
                }
                writer.writerow(row)
                f.flush()
                count += 1
                print(
                    f"\r{tick-start:6.1f}s | latency={latency:7.3f} ms"
                    f" | memory PSI={mem_some:.2f}% | samples={count}",
                    end="", flush=True
                )
                time.sleep(max(0, INTERVAL - (time.monotonic() - tick)))

    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        server.shutdown()
        server.server_close()

    print(f"\nSamples recorded: {count}")
    print(f"CSV saved to: {OUTPUT}")

if __name__ == "__main__":
    main()
