# DiffDigest

**Gauri Gandhi | AI-assisted portfolio prototype**

Paste a unified diff and turn the patch into a structured, explainable review brief without executing code.

## Run locally

Python 3.10+ (standard library only).

```sh
python server.py --port 8100
```

Open http://127.0.0.1:8100. A synthetic sample runs on load. Replace it, click Analyze, and optionally export the result JSON.

## Architecture

Browser (HTML/CSS/JS) → loopback HTTP JSON API → deterministic Python computation → results table and summary. All input is processed in memory. No database, external inference, telemetry, paid API or project file access.

## Tests

```sh
python -m unittest -v
```

Tests cover real analysis, invalid input, localhost HTTP entry point, security headers, Host/Origin rejection and request bounds. The server also applies an 8-second per-socket inactivity timeout.

## Limitations

Unified, single-line diff headers only; no binary, rename detail, combined diff or semantic analysis. It never executes or reads repository files. Keyword cues are heuristic. No production deployment or client engagement is claimed. Do not expose this development server to the network. No genuine LLM/model integration claimed.
