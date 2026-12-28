# JobQueueLab

**Gauri Gandhi | AI-assisted portfolio prototype**

Model a single-worker FIFO queue with explicit arrival times, simulated failed attempts and deterministic retry backoff.

## Run locally

Python 3.10+ (standard library only).

```sh
python server.py --port 8101
```

Open http://127.0.0.1:8101. A synthetic sample runs on load. Replace it, click Analyze, and optionally export the result JSON.

## Architecture

Browser (HTML/CSS/JS) → loopback HTTP JSON API → deterministic Python computation → results table and summary. All input is processed in memory. No database, external inference, telemetry, paid API or project file access.

## Tests

```sh
python -m unittest -v
```

Tests cover real analysis, invalid input, localhost HTTP entry point, security headers, Host/Origin rejection and request bounds. The server also applies an 8-second per-socket inactivity timeout.

## Limitations

Single-worker, integer-time, deterministic FIFO by ready tick then insertion order; no real scheduling, concurrency, external queues or execution. Exponential retry capped at five. No production deployment or client engagement is claimed. Do not expose this development server to the network. No genuine LLM/model integration claimed.
