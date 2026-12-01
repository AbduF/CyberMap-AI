"""CyberMap AI internet speed monitor.

Cloudflare speed endpoints: latency probe every 10 s, on-demand 1 MB download
test. Honest offline state when the host has no outbound access.
"""
import threading
import time

import requests

LATENCY_URL = "https://speed.cloudflare.com/__down?bytes=0"
DOWNLOAD_URL = "https://speed.cloudflare.com/__down?bytes=1000000"
PROBE_INTERVAL = 10.0
SAMPLES = 3
TIMEOUT = 6
USER_AGENT = "CyberMapAI/1.0.3"


class SpeedMonitor:
    def __init__(self):
        self.lock = threading.Lock()
        self.online = None                 # None = unknown yet
        self.ping_ms = None
        self.jitter_ms = None
        self.download_mbps = None
        self.testing = False
        self.last_test = None
        self.last_probe = None
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        if self._thread is None:
            self._thread = threading.Thread(target=self._loop, daemon=True,
                                            name="cybermap-speed")
            self._thread.start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        while not self._stop.is_set():
            self.probe_latency()
            self._stop.wait(PROBE_INTERVAL)

    # ------------------------------------------------------------- latency
    def probe_latency(self):
        samples = []
        try:
            for _ in range(SAMPLES):
                t0 = time.perf_counter()
                requests.get(LATENCY_URL, timeout=TIMEOUT,
                             headers={"User-Agent": USER_AGENT})
                samples.append((time.perf_counter() - t0) * 1000.0)
            ping = min(samples)
            jitter = max(samples) - min(samples)
            with self.lock:
                self.online = True
                self.ping_ms = round(ping, 1)
                self.jitter_ms = round(jitter, 1)
                self.last_probe = time.time()
        except Exception:
            with self.lock:
                self.online = False
                self.ping_ms = None
                self.jitter_ms = None
                self.last_probe = time.time()

    # ------------------------------------------------------------- download
    def run_download_test(self):
        """On-demand 1 MB test; returns the snapshot right away."""
        with self.lock:
            if self.testing:
                return self.snapshot()
            self.testing = True
        try:
            t0 = time.perf_counter()
            resp = requests.get(DOWNLOAD_URL, timeout=15,
                                headers={"User-Agent": USER_AGENT})
            elapsed = max(0.001, time.perf_counter() - t0)
            mbits = (len(resp.content) * 8) / 1e6
            mbps = round(mbits / elapsed, 2)
            with self.lock:
                self.online = True
                self.download_mbps = mbps
                self.last_test = time.time()
        except Exception:
            with self.lock:
                self.online = False
                self.download_mbps = None
                self.last_test = time.time()
        finally:
            with self.lock:
                self.testing = False
        return self.snapshot()

    # ------------------------------------------------------------- snapshot
    def snapshot(self):
        with self.lock:
            return {
                "online": self.online,
                "ping_ms": self.ping_ms,
                "jitter_ms": self.jitter_ms,
                "download_mbps": self.download_mbps,
                "testing": self.testing,
                "last_test": self.last_test,
                "last_probe": self.last_probe,
            }
