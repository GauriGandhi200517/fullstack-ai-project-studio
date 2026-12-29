# MetricMosaic

Personal portfolio prototype. Developed with AI assistance as a personal portfolio prototype, not client work.

Translate prediction scores into decisions you can actually inspect.

## Actual workflow

Computes binary confusion counts, F1/precision/recall/specificity and Brier score, audits equal-width probability calibration bins, and evaluates a fixed threshold sweep with the entered threshold.

## Run locally

Requires Python 3.10+ only; no external model, subscription, API key, or pip installation. Run `python app.py` in this directory, then open http://127.0.0.1:8000. `PORT` changes the port; `HOST` defaults to loopback. Click Evaluate threshold after editing the synthetic demo CSV or supplying your own non-sensitive data. Inspect the evidence tabs, adjust settings, switch light/dark theme (preference stored in the browser only), and export JSON.

## Input format

CSV columns: id, actual (0/1), score (0..1).

Scores are user-supplied probabilities, not generated predictions. Empty metric denominators are displayed as undefined. Calibration estimates are descriptive, not statistical guarantees.

## Implementation and security

Python standard-library HTTP service and bounded CSV validation. All calculations are deterministic and performed in memory; no dataset persistence, cookies, outbound network calls, external assets or paid dependencies. Text results are rendered via textContent. The server sets CSP, no-sniff, no-store and frame protection; only explicit static resources are served. Requests are bounded to 220 KB, 1,000 rows and limited numeric ranges. The prototype is intended for loopback use; review authentication, rate limits, logging, TLS and hosting isolation separately before public multi-user service.

## Verification

Run `python -m unittest -v test_app.py` for unit and real HTTP entry-point checks. Synthetic demo data is for illustration. Public live deployment has NOT been performed or verified.

### Recorded verification

15 Python algorithm + localhost HTTP tests passed. Node DOM simulation tested rendering, tabs, theme, form editing/reset, JSON export and errors; this is not actual browser QA. The included `sample-result.json` is a computed synthetic result; preview images are omitted from this source-only release. Sandboxed Chromium could not launch in the build environment. No public HTTPS deployment was attempted or verified.
