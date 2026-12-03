# CyberMap AI - live open-data feed (v1.0.4)

Since v1.0.4 the dashboard can run on **real attacker intelligence** from free,
key-less open sources. This document explains where the data comes from, how
it becomes dashboard events, and the honesty rules that govern the whole
pipeline. The adapter lives in `core/live_feed.py`; configuration in
`config.py` / `.env.example`.

## Sources

| Provider | Endpoint (free, no API key) | What it provides | Cadence |
| --- | --- | --- | --- |
| DShield / Internet Storm Center | `https://www.dshield.org/api/topports/{n}?json` | Real targeted-port volumes - daily aggregates of millions of firewall/honeypot records from volunteer sensors | polled every 5 min |
| DShield / ISC | `https://www.dshield.org/api/topips/{n}?json` | Real top attacker IPs with daily report counts | polled every 5 min |
| abuse.ch Feodo Tracker | `https://feodotracker.abuse.ch/downloads/ipblocklist.json` | Currently tracked botnet C2 servers (IP, port, malware family, country) | polled every 5 min |
| ip-api.com (batch) | `http://ip-api.com/batch` | Attacker IP -> country + coordinates (in-memory cache, 7-day TTL, max 100 IPs/request) | 1 batch call per refresh |

Schemas were verified live on 2026-12-01. The DShield/ISC API answers in XML
by default and sometimes in JSON - both shapes are parsed
(`core/live_feed.py::_parse_any`):

```
topports entry: <rank> <targetport> <records> <targets> <sources>
topips   entry: <rank> <source> <reports> <targets>
feodo    entry: ip_address, port, status, country, malware, first_seen, ...
```

## How aggregates become events

Open feeds publish *aggregates*, not event streams. The adapter samples them
into representative events the engine can ingest:

1. **Volume** - `sum(topports.records)` is the real daily record total; the
   real rate shown in the KPI is `records_total / 1440` per minute.
2. **Attack type** - each targeted port maps to a documented mix of the 12
   vectors (`PORT_TYPES` in `core/live_feed.py`); a port is picked weighted by
   its real record count, then a vector by the port's mix.
3. **Origin** - an attacker IP is picked weighted by real report counts and
   geolocated (country + coordinates). If geo enrichment is disabled or a
   lookup misses, the cached attacker-country distribution is used.
4. **C2 markers** - ~15% of drawn events come from the Feodo list (vector
   `botnet_c2`, severity `critical`, at the C2 server's coordinates).
5. **Drawn rate** - the canvas renders a capped trickle (`DISPLAY_RATE_PER_MIN
   = 90/min`) so browsers and Pis stay smooth; the KPI still shows the real
   rate. This scaling is deliberate and disclosed here and in the UI note.

## Honesty rules

- Every emitted event is sampled from **real** aggregates: a real targeted
  port, a real attacker country/IP or a real C2 location. Nothing is invented.
- Open feeds disclose **attackers, not victims**. Live events therefore carry
  `src_only=true`, the map draws **attacker-origin pulses** instead of arcs,
  and the target-countries card shows an honest empty state
  ("Open feeds disclose attackers, not victim countries").
- Mode switching is transparent: the header badge (`LIVE FEED` /
  `SIMULATED FEED`) and the footer system line always reflect the actual
  state (`/api/state -> feed.mode`). Data older than 30 minutes counts as
  stale and flips the dashboard back to the documented simulation.
- The UAE mini-map stays a **labeled local simulation** in both modes - no
  open feed publishes per-city victim data for the UAE. In live mode it
  carries a visible `LOCAL SIMULATION` chip.

## Configuration

```bash
CYBERMAP_LIVE_FEED=1            # 0 = simulation only, no outbound feed calls
CYBERMAP_LIVE_FEED_INTERVAL=300 # refresh cadence in seconds (60..3600)
CYBERMAP_LIVE_GEO=1             # attacker IP geolocation via ip-api.com
```

`/api/health` exposes the feed state for monitoring:

```json
{"feed": {"mode": "live", "live": true,
          "providers": {"dshield_topports": true, "dshield_topips": true,
                         "abuse_ch_feodo": true, "geo_ip_api": true},
          "real_rate_per_min": 3471.2, "records_total": 4998528,
          "ports_tracked": 30, "countries_seen": 9, "c2_tracked": 7, ...}}
```

## Offline / restricted networks

Feeds are plain HTTPS/HTTP GET/POST calls made by the server. If a corporate
proxy, captive network or blocklist (some networks block DShield ranges)
makes them unreachable, the feed records the error and the dashboard runs the
documented simulation until the next successful poll - no crash, no stale
data shown as live. Data older than `STALE_AFTER` (30 min) is also treated as
simulated. Raspberry Pi note: the pipeline adds ~3 small HTTP calls every 5
minutes and one ip-api batch (<= 100 IPs); this is negligible for the Pi.

## Plugging in your own telemetry

The engine accepts any stream of `AttackEvent`-shaped dicts (see
`core.attack_engine.AttackEngine._make_event` for the documented contract).
Live events add two optional fields:

```python
{"src_only": True,        # origin pulse instead of arc
 "provider": "your-feed", # shown in /api payloads, useful for auditing
 "ip": "1.2.3.4"}         # optional, for downstream consumers
```

Drop-in candidates: AbuseIPDB blacklist (API key required), GreyNoise
community stream (key required), your own IDS/SIEM export, or a passive DNS
feed. Implement a `refresh()` + `make_events(n, rng)` + `status()` triple
mirroring `core/live_feed.py::LiveFeed` and call
`engine.attach_live_feed(your_feed)` in `app.py`.

## Tests

`tests/test_live_feed.py` covers XML/JSON parsing, port->vector mapping,
geo enrichment, the event contract, offline fallback, staleness, engine
integration and trickle scaling - all offline via mocked HTTP helpers, so
`python -m pytest tests/ -q` never touches the network.
