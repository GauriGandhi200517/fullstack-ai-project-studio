# ExperimentForge
**Reproducible blocked randomization** — original portfolio prototype by the project author, with AI assistance.

Allocate synthetic units to treatment/control with a reproducible seed and transparent rounding. Review output before using any research plan.

## Start locally
- Python 3.10+; no external dependencies or keys.
- In this app directory, run `python server.py --host 127.0.0.1 --port 8000`.
- Browse to http://127.0.0.1:8000; the editable synthetic example computes immediately.
- Edit rows and click Run analysis; reset demo, switch light/dark theme, or export the current result as JSON.
- `PORT` environment variable supplies the default port if no explicit `--port` is passed. For a future reviewed hosting pilot, the explicit entrypoint is `python server.py --host 0.0.0.0`. This demo server is not production-hardened.

## Endpoints
- `GET /`: app UI; static assets are allowlisted.
- `GET /health`: JSON ok health check.
- `POST /api/analyze`: JSON request matching the fields in `config.json` demo. Server returns metrics, chart items, table and insights; 400 on invalid inputs.

## Method & caveats
- Seed 42; target treatment 50%, actual 54.5%. Results reproducible using same inputs.
- Treatment count rounded per block, constrained so blocks of ≥2 contain both groups. Single-unit blocks may contain one group only.
- Simulation only. No sample-size or causal validity guarantee; no human subject allocation or ethical approval workflow.

## Verification
- `python -m unittest discover -v`: **16** automated tests passed (domain logic and actual localhost HTTP integration).
- With that local server running: `node test_ui.cjs http://127.0.0.1:8000 .`. Actual JavaScript executed with a mocked DOM and real fetch to server; tested initial computed output, light/dark theme, add/remove rows, stale-state guard, re-submit and reset.
Preview images are excluded from this source-only release.
- Browser rendering could not be tested because installed Chromium could not launch with sandbox intact; cloud-loopback browser also unavailable. No public deployment, external profile update, paid API or account change.
- Stateless, no data retention or outbound calls. No CORS grant; bounded 64 KiB JSON request, strict schema, escaped text via textContent, non-finite and duplicate JSON rejection. CSP and explicit route allowlist. Do not input sensitive real data.
