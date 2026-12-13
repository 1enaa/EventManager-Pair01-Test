#!/usr/bin/env python3
"""Load generator for Lab 9 (Task 5).

Sends a steady stream of HTTP GET requests to --target and, with
--inject-errors, mixes in requests to a fault endpoint that returns HTTP 500
so the error-rate panel and the HighErrorRate alert can be triggered.

Uses only the Python standard library.

Examples:
    python tests/simulate_load.py --target http://localhost:8001/events/ --rate 50 --inject-errors
    python tests/simulate_load.py --target http://localhost/events/ --rate 50 --inject-errors --duration 120
"""
import argparse
import random
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin

lock = threading.Lock()
stats = {"total": 0, "2xx": 0, "4xx": 0, "5xx": 0, "failed": 0}
latencies = []


def send(url):
    """Send one request and record the outcome."""
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            code = resp.status
    except urllib.error.HTTPError as exc:
        code = exc.code
    except Exception:
        code = None
    elapsed = time.perf_counter() - start

    with lock:
        stats["total"] += 1
        if code is None:
            stats["failed"] += 1
        elif code >= 500:
            stats["5xx"] += 1
        elif code >= 400:
            stats["4xx"] += 1
        else:
            stats["2xx"] += 1
        latencies.append(elapsed)


def snapshot_and_reset():
    with lock:
        snap = dict(stats)
        lat = latencies[:]
        latencies.clear()
        for key in stats:
            stats[key] = 0
    return snap, lat


def report(snap, lat, elapsed):
    avg_ms = (sum(lat) / len(lat) * 1000) if lat else 0
    err_pct = (snap["5xx"] / snap["total"] * 100) if snap["total"] else 0
    print(
        f"[{elapsed:6.0f}s] sent={snap['total']:4d}  2xx={snap['2xx']:4d}  "
        f"4xx={snap['4xx']:3d}  5xx={snap['5xx']:4d}  failed={snap['failed']:3d}  "
        f"5xx%={err_pct:5.1f}  avg={avg_ms:6.1f}ms"
    )


def main():
    parser = argparse.ArgumentParser(description="HTTP load generator for Lab 9")
    parser.add_argument("--target", required=True, help="URL to load, e.g. http://localhost:8001/events/")
    parser.add_argument("--rate", type=float, default=10, help="requests per second (default 10)")
    parser.add_argument("--duration", type=float, default=0, help="seconds to run (default 0 = until Ctrl+C)")
    parser.add_argument("--inject-errors", action="store_true", help="send some requests to the fault endpoint (HTTP 500)")
    parser.add_argument("--error-ratio", type=float, default=0.3, help="fraction of requests that fail when injecting (default 0.3)")
    parser.add_argument("--error-path", default="/debug/error", help="fault endpoint path (default /debug/error)")
    args = parser.parse_args()

    if args.rate <= 0:
        parser.error("--rate must be greater than 0")

    error_url = urljoin(args.target, args.error_path)
    print(f"Target: {args.target}  |  rate: {args.rate}/s")
    if args.inject_errors:
        print(f"Error injection: {args.error_ratio:.0%} of requests -> {error_url}")
    print("Press Ctrl+C to stop.\n")

    interval = 1.0 / args.rate
    workers = max(4, min(100, int(args.rate * 2)))
    begin = time.perf_counter()
    next_send = begin
    next_report = begin + 1

    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            while True:
                now = time.perf_counter()
                if args.duration and now - begin >= args.duration:
                    break

                if now >= next_send:
                    url = args.target
                    if args.inject_errors and random.random() < args.error_ratio:
                        url = error_url
                    pool.submit(send, url)
                    next_send += interval
                else:
                    time.sleep(min(0.005, next_send - now))

                if now >= next_report:
                    snap, lat = snapshot_and_reset()
                    report(snap, lat, now - begin)
                    next_report += 1
    except KeyboardInterrupt:
        print("\nStopping...")

    time.sleep(0.5)
    snap, lat = snapshot_and_reset()
    if snap["total"]:
        report(snap, lat, time.perf_counter() - begin)
    print("Done.")


if __name__ == "__main__":
    main()