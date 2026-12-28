# StateTrail | Finite-state reachability & event trace

**Gauri Gandhi — personal portfolio prototype, local only.** AI-assisted project development. No client, paid APIs, public deployment, or external account activity represented.

## What it does
Validate a small deterministic finite-state machine before implementation.

Add distinct states and an initial state; enter source | event | destination transitions and an event sequence. The API validates the transition map, traverses reachability, stops on the first rejected event, and returns a structured node/edge map and trace.

## Run locally
Requires Python 3.11+ (3.12 verified); standard library only. ClockHarbor additionally uses the OS IANA timezone database (Linux typically includes it; on Windows install a trusted IANA database such as the Python tzdata package if needed).

```bash
python server.py --port 8765
```

Open http://127.0.0.1:8765 and click **Analyze**. **Restore sample** restores the bundled synthetic example. Stop the process with Ctrl+C. The server intentionally binds only to loopback; do not expose or deploy it as-is.

## Architecture
- Original themed responsive HTML/CSS and vanilla JavaScript frontend.
- `logic.py`: independent domain analysis with validation and deterministic output.
- `server.py`: JSON POST `/api/analyze`, GET `/health`, explicit static allowlist; loopback host check, origin check, 64 KB request cap, JSON-only, CSP and no-store, no request logging or persisted data.
- UI uses textContent and DOM attribute setters rather than rendering user HTML; no external assets.
- `sample-input.json` and `sample-output.json`: reproducible synthetic example.

## Verified tests
```bash
python -m unittest -q
node --check app.js
```
15/15 unittest logic + real localhost HTTP checks passed, including invalid input, origin/host rejection, path allowlist and request body limit. JavaScript syntax check passed. Bundle-level Node DOM simulation also ran the actual UI logic against this API and verified success → invalid request → restore sample (HTTP 200 → 400 → 200). A real visual browser screenshot could not be produced because Chromium executable is unavailable in cloud image. `cover.png` is a designed evidence card with verified synthetic sample output, **not** a screenshot.

## Limitations
Only deterministic machines are supported; each source/event pair has exactly one destination. Empty trace is allowed. The diagram is a connectivity view, not an auto-layout proof of program correctness; directional facts are listed in the transition table. No arbitrary code is executed.

No login or multi-user service security is provided because this is a local single-user prototype. A public release needs an authenticated/rate-limited production hosting setup, deployment-specific origin/security validation, actual browser accessibility and mobile QA, and HTTPS. No claim of production readiness or live hosting.
