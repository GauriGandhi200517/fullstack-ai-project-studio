# SprintScope

Make a sprint commitment the team can actually keep. Compare backlog story points with delivery capacity, reserve a buffer, and identify next-sprint spillover without claiming a delivery guarantee.

Personal portfolio project, developed with AI assistance. This is a local demonstration, not publicly hosted, client commissioned, or a production service.

## Run

Python 3.10+; no external dependencies or API keys.

```sh
python app.py --port 8000
```

Visit http://127.0.0.1:8000. Change the editable example, or add/remove rows, click **Plan sprint scope** and toggle light/dark theme. The app stores no user data; input is sent only to its own local backend and processed in memory.

## What it does

A deterministic greedy commitment heuristic: reserve floor-rounded usable capacity, sort by priority then entered order, fit entire stories, and forecast a second sprint at unchanged capacity. Later smaller stories may fit when a larger one does not. It is not a velocity prediction or resource-level guarantee; do not use story points as individual performance scores.

## Validation and security

50 backlog items · 1–100 points each · 1–200 capacity · 0–50% buffer. The API accepts only explicit fields and bounded input lengths, rejects invalid or duplicate identifiers where appropriate, rejects malformed JSON and payloads above 64 KiB, and serves only allowlisted static paths. No arbitrary file reads, network fetches, or unsafe HTML interpolation. Data is rendered via textContent. CSP restricts scripts/styles/connect to the local origin, with no framing or forms. No secrets, analytics, tracking or paid services. Localhost binding by default; for a reviewed hosted deployment use a secure HTTPS terminator and external request throttling. This demo has no authentication, durable storage, or abuse-rate control; do not upload private data.

## Tests

```sh
python -m unittest -v
```

HTTP tests validate the actual web entry point and calculation API for the synthetic example, schema failures, size limits, content type, security headers, and traversal rejection. Domain calculations have separate boundary and correctness tests.

