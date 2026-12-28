# ConfigHarbor

**Gauri Gandhi | AI-assisted portfolio prototype**

Compare two synthetic JSON configurations, flag added/removed paths and type changes, and inventory missing required keys.

## Run locally

Python 3.10+ (standard library only).

```sh
python server.py --port 8102
```

Open http://127.0.0.1:8102. A synthetic sample runs on load. Replace it, click Analyze, and optionally export the result JSON.

## Architecture

Browser (HTML/CSS/JS) → loopback HTTP JSON API → deterministic Python computation → results table and summary. All input is processed in memory. No database, external inference, telemetry, paid API or project file access.

## Tests

```sh
python -m unittest -v
```

Tests cover real analysis, invalid input, localhost HTTP entry point, security headers, Host/Origin rejection and request bounds. The server also applies an 8-second per-socket inactivity timeout.

## Limitations

Synthetic data only. Dotted dictionary keys rejected; arrays compare as a whole, not element diffs. Sensitive-looking root/object key rejection is not a comprehensive secret detector. Local data is not persisted. No production deployment or client engagement is claimed. Do not expose this development server to the network. No genuine LLM/model integration claimed.
