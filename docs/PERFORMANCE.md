# CyberMap AI - Performance notes

All numbers below come from the project's own measurement runs with
`scripts/benchmark.py`; re-run them on your hardware and paste your results into
this file to keep the record current.

## How to benchmark your unit

```bash
python3 scripts/benchmark.py --base http://127.0.0.1:8000
```

The script reports HTTP latency percentiles, requests/sec, SSE message rate and
server RSS. Suggested routine:

1. Boot fresh and let the engine reach steady state (~2 minutes, EMA rates warm).
2. Run the script unloaded, then again with the dashboard open in a few browser tabs
   to simulate kiosk-style load.
3. Paste the output into this file, noting the hardware and date.

## Baseline - x86 CI-class host (2 vCPU)

| Metric | Value |
| --- | --- |
| `/api/state` latency | p95 **2 ms** |
| `/api/state` throughput | ~520 req/s |
| Index page throughput | ~810 req/s |
| SSE stream | ~1 msg/s per client (~0.8 KB avg) |
| Server RSS | **53 MB** (53-54 MB under a 30-minute soak, no leak trend) |

### v1.0.3 build verification run (2026-12, CI-class sandbox)

Measured during the release QA pass (see docs/QA_SECURITY_REVIEW.md):

| Metric | Value |
| --- | --- |
| `/` latency | p50 1.8 ms, p95 3.3 ms, p99 6.3 ms |
| `/api/state` latency | p50 2.3 ms, p95 3.8 ms, p99 4.7 ms |
| `/` throughput | ~658 req/s, 0 errors |
| `/api/state` throughput | ~502 req/s, 0 errors |
| SSE frames | ~2-3 small frames/s per client (attacks + uae + stats) |
| Server RSS | **51.3 MB** under load |

## Raspberry Pi 3 Model B+ (1 GB RAM, 100 Mbit Ethernet)

| Metric | Budget on this device |
| --- | --- |
| Server RAM | ~55 MB (2 gunicorn workers, SSE stream included) |
| CPU | ~1-3% idle ticking, ~40-80 req/s burst for JSON APIs |
| First render | ~2-3 s (55 KB world JSON, 0.4 KB UAE outline, ~15 KB state) |
| Network | 1 MB speed test takes ~0.1-3 s depending on link (Ethernet/Wi-Fi) |
| Chromium kiosk | +300-400 MB - enable zram, close other apps |

On first boot of a kiosk client, the dashboard auto-detects the Pi (4 CPU cores)
and switches into `perf-low` mode: backdrop blur off, 24 fps cap, reduced
animations.

## Service limits (systemd)

The bundled `deploy/cybermap-ai.service` caps the server at `MemoryMax=350M`
with 2 gunicorn workers x 4 threads - safe to run alongside a Chromium kiosk on
a 1 GB unit with zram enabled.

## Client-side steady state

- ~1 SSE message/s/client (~0.8 KB) - dozens of wall displays stay well within a
  100 Mbit link.
- `perf-low` degradation verified by simulating a 4-core client: blur disabled,
  FPS capped at 24, reduced animations.
