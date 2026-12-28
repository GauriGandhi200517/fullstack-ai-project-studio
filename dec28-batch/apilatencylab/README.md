# ApiLatencyLab

**Gauri Gandhi | AI-assisted portfolio prototype**

Compare baseline and candidate latency samples using nearest-rank percentiles, failure rates and a clear regression threshold.

## Run locally

Python 3.10+ (standard library only).

```sh
python server.py --port 8104
```

Open http://127.0.0.1:8104. A synthetic sample runs on load. Replace it, click Analyze, and optionally export the result JSON.

## Architecture

Browser (HTML/CSS/JS) → loopback HTTP JSON API → deterministic Python computation → results table and summary. All input is processed in memory. No database, external inference, telemetry, paid API or project file access.

## Tests

```sh
python -m unittest -v
```

Tests cover real analysis, invalid input, localhost HTTP entry point, security headers, Host/Origin rejection and request bounds. The server also applies an 8-second per-socket inactivity timeout.

## Limitations

Nearest-rank percentiles only, no confidence intervals or traffic instrumentation. Samples and failure flags are supplied by the user; no real HTTP probing. No production deployment or client engagement is claimed. Do not expose this development server to the network. No genuine LLM/model integration claimed.
