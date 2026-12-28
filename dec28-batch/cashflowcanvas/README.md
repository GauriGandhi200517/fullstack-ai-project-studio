# CashFlowCanvas — Gauri Gandhi

**Personal portfolio prototype · AI-assisted development**

Model how collections and expenses affect monthly cash balance. Adjust opening cash in an illustrative scenario.

## Features
- Editable synthetic CSV scenario; server-side validation and computation.
- KPI cards and ranked or structured result table; downloadable JSON.
- Responsive interface; no account, API key, external model, or paid subscription.
- Illustrative scenario, not financial or investment advice. No real bank connection.

## Run locally
Python 3.10+; no third-party dependencies.
```bash
python app.py 8000
```
Open http://127.0.0.1:8000. Change the port if another app uses it.

## Test
```bash
python -m unittest -v
```
Unit and live loopback HTTP integration checks; exact sample is synthetic. Invalid inputs, cross-origin requests and invalid Host headers are rejected. UI renders untrusted cells as plain text.

## Architecture
Browser HTML/CSS/JS → local JSON endpoint → validated Python computation → structured results. No persistent server storage; inputs and results remain in the current browser session unless exported. Review downloaded JSON before sharing.

## Scope
Illustrative scenario, not financial or investment advice. No real bank connection. This is a local demo rather than a production deployment or client engagement. Public deployment would require additional access controls, security review, and load testing.

Built as a personal project by Gauri Gandhi.
