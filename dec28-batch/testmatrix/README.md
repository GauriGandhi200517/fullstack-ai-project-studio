# TestMatrix

**Gauri Gandhi | AI-assisted portfolio prototype**

Map synthetic requirements to test conditions and find missing scenarios or conditions that only have failing or blocked tests.

## Run locally

Python 3.10+ (standard library only).

```sh
python server.py --port 8103
```

Open http://127.0.0.1:8103. A synthetic sample runs on load. Replace it, click Analyze, and optionally export the result JSON.

## Architecture

Browser (HTML/CSS/JS) → loopback HTTP JSON API → deterministic Python computation → results table and summary. All input is processed in memory. No database, external inference, telemetry, paid API or project file access.

## Tests

```sh
python -m unittest -v
```

Tests cover real analysis, invalid input, localhost HTTP entry point, security headers, Host/Origin rejection and request bounds. The server also applies an 8-second per-socket inactivity timeout.

## Limitations

Coverage measures mapped conditions, not code execution or statement/branch coverage. Test statuses supplied by user. No test execution or repository access. No production deployment or client engagement is claimed. Do not expose this development server to the network. No genuine LLM/model integration claimed.
