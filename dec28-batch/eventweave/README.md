# EventWeave

**Gauri Gandhi — AI-assisted personal portfolio prototype.**

Flags overlapping sessions in the same venue and assigns whole guest parties to the first available table using a deterministic seating heuristic. No invitations, notifications or bookings.

## Start locally

Requires Python 3.10+; no pip packages, accounts, external APIs or paid services.

```sh
python app.py --port 8000
```

Open http://127.0.0.1:8000 in a browser. The editable sample is synthetic. Add/edit/remove rows, click Analyze now, then export the result JSON if desired.

## Architecture

Responsive HTML/CSS + vanilla JavaScript → POST /api/analyze → Python standard-library local HTTP backend → deterministic calculations → JSON UI. GET /health checks the server. No database or server persistence; inputs are temporary. There is no external AI inference.

## Verification

```sh
python -m unittest -v
```

Includes algorithm assertions, input validation and loopback HTTP API checks. The server rejects unexpected Host/Origin, non-JSON request bodies and oversized input; rendering is text-only. No secrets or user accounts. Local prototype only; do not expose the server to the internet without production review.

## Limitations

Single-session manual input and sample data, no authentication, sync, production deployment or external integrations. The displayed analysis is rule-based, not a learned or generative AI model. No claim of commercial client engagement.
