# DependencyRibbon

Find the work that controls your deadline. Map task dependencies, calculate earliest and latest starts, and see critical versus flexible work.

Personal portfolio project, developed with AI assistance. This is a local demonstration, not publicly hosted, client commissioned, or a production service.

## Run

Python 3.10+; no external dependencies or API keys.

```sh
python app.py --port 8000
```

Visit http://127.0.0.1:8000. Change the editable example, or add/remove rows, click **Map critical path** and toggle light/dark theme. The app stores no user data; input is sent only to its own local backend and processed in memory.

## What it does

The directed graph is validated and processed in topological order; earliest dates use the maximum prerequisite finish, latest dates use backward minimum successor starts, and slack is latest minus earliest. Multiple critical branches and independent tasks are supported. This is a deterministic schedule without resource leveling. The native progress bar encodes duration; explicit labels give earliest interval (not a Gantt chart).

## Validation and security

40 tasks · 1–365 days each · acyclic dependencies. The API accepts only explicit fields and bounded input lengths, rejects invalid or duplicate identifiers where appropriate, rejects malformed JSON and payloads above 64 KiB, and serves only allowlisted static paths. No arbitrary file reads, network fetches, or unsafe HTML interpolation. Data is rendered via textContent. CSP restricts scripts/styles/connect to the local origin, with no framing or forms. No secrets, analytics, tracking or paid services. Localhost binding by default; for a reviewed hosted deployment use a secure HTTPS terminator and external request throttling. This demo has no authentication, durable storage, or abuse-rate control; do not upload private data.

## Tests

```sh
python -m unittest -v
```

HTTP tests validate the actual web entry point and calculation API for the synthetic example, schema failures, size limits, content type, security headers, and traversal rejection. Domain calculations have separate boundary and correctness tests.

