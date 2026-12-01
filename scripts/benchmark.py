#!/usr/bin/env python3
"""CyberMap AI benchmark: latency percentiles, throughput, SSE rate, server RSS.

Usage:
    python3 scripts/benchmark.py --base http://127.0.0.1:8000
"""
import argparse
import json
import statistics
import threading
import time

import requests


def percentile(sorted_values, p):
    if not sorted_values:
        return 0
    idx = min(len(sorted_values) - 1, max(0, int(len(sorted_values) * p / 100)))
    return sorted_values[idx]


def latency(base, path, n, headers=None):
    times = []
    for _ in range(n):
        t0 = time.perf_counter()
        requests.get(base + path, timeout=10, headers=headers or {})
        times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    return {
        "path": path,
        "n": n,
        "p50_ms": round(percentile(times, 50), 2),
        "p95_ms": round(percentile(times, 95), 2),
        "p99_ms": round(percentile(times, 99), 2),
        "mean_ms": round(statistics.mean(times), 2),
    }


def throughput(base, path, workers=10, seconds=3.0):
    counts = [0] * workers
    stop = time.time() + seconds
    errors = [0]

    def worker(i):
        while time.time() < stop:
            try:
                r = requests.get(base + path, timeout=10)
                if r.status_code == 200:
                    counts[i] += 1
                else:
                    errors[0] += 1
            except Exception:
                errors[0] += 1

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(workers)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    total = sum(counts)
    return {
        "path": path,
        "workers": workers,
        "seconds": seconds,
        "req_per_s": round(total / seconds, 1),
        "errors": errors[0],
    }


def sse_rate(base, seconds=5.0):
    """Count SSE messages in a window via raw streaming."""
    import socket

    host = base.split("//")[1].split(":")[0]
    port = int(base.split(":")[-1] or 80)
    count = 0
    t0 = time.time()
    try:
        sock = socket.create_connection((host, port), timeout=10)
        sock.sendall(
            b"GET /api/stream HTTP/1.1\r\nHost: " + host.encode() +
            b"\r\nAccept: text/event-stream\r\n\r\n")
        sock.settimeout(1.0)
        buf = b""
        while time.time() - t0 < seconds:
            try:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                buf += chunk
                count += buf.count(b"\nevent:") + (1 if buf.startswith(b"event:") else 0)
                buf = buf[b"\nevent:".rfind(b"e") + 6 if b"event:" in buf else 0:]
            except socket.timeout:
                pass
        sock.close()
    except Exception as exc:
        return {"error": str(exc)[:80]}
    return {"messages": count, "seconds": seconds,
            "msg_per_s": round(count / seconds, 2)}


def rss_mb(base):
    try:
        h = requests.get(base + "/api/health", timeout=5).json()
        return h.get("rss_mb")
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8000")
    args = ap.parse_args()
    base = args.base.rstrip("/")

    print(f"CyberMap AI benchmark -> {base}")
    print(f"time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    for path in ("/", "/api/state"):
        print("latency ", json.dumps(latency(base, path, 200)))
    print()
    for path in ("/", "/api/state"):
        print("throughput", json.dumps(throughput(base, path)))
    print()
    print("sse", json.dumps(sse_rate(base)))
    mb = rss_mb(base)
    print(f"server RSS: {mb} MB" if mb is not None else "server RSS: n/a")
    print()
    print("Paste this output into docs/PERFORMANCE.md (note hardware + date).")


if __name__ == "__main__":
    main()
