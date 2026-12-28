# LeaseLedger — Gauri Gandhi

**Personal portfolio prototype · AI-assisted development**

Order simulated maintenance tickets by issue category, urgency and days open; surface requests requiring human escalation.

## Features
- Editable synthetic CSV scenario; server-side validation and computation.
- KPI cards and ranked or structured result table; downloadable JSON.
- Responsive interface; no account, API key, external model, or paid subscription.
- No tenant information, no legal or safety determination. For emergencies use a qualified responder.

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
No tenant information, no legal or safety determination. For emergencies use a qualified responder. This is a local demo rather than a production deployment or client engagement. Public deployment would require additional access controls, security review, and load testing.

Built as a personal project by Gauri Gandhi.
