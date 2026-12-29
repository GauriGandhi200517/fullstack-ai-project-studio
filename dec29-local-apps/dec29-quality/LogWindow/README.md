# LogWindow

Personal portfolio project built with AI assistance.

Synthetic log-count window analyzer with median preceding buckets; flags bursts without drawing conclusions about their cause. Missing buckets are marked as zero events in the supplied dataset, not factual absence.

## Run locally (Python 3.10+, standard library only)

`python server.py --port 8765` then open http://127.0.0.1:8765. GET /health returns JSON. POST /api/analyze accepts the exact fields in sample.json. Use the bundled synthetic sample only; avoid private or identifying data. The local backend validates inputs, limits body dimensions, rejects cross-origin requests, uses an explicit static asset allowlist, and has no external service or file modifications. It is not a public deployment; additional production security, access controls, rate limits and hosting review are necessary before public exposure.

## Tests

`python -m unittest -v`. Original responsive frontend has dark/light themes and safe text-only DOM rendering. See TEST-RESULTS.txt for recorded tests and browser limitations.
