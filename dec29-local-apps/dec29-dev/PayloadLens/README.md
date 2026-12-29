# PayloadLens

Personal portfolio project developed with AI assistance.

Measure raw and compact UTF-8 byte size, then see which top-level fields contribute most. Supports one object or a JSON array without invoking an external API.

## Run locally
Requires Python 3.10+ and a modern browser. No paid API or dependency. Run `python server.py --port 8765` and open http://127.0.0.1:8765/.

## Workflow
Load example, edit inputs, Analyze, inspect computed metrics and table, export JSON. Choose light or dark theme.

Paste valid JSON as raw text. Compact byte size uses deterministic JSON serialization, not compressed wire size. Fields show separately serialized value bytes; contributions do not include key/delimiter overhead.

## Testing
`python -m unittest -v test_engine` tests independent algorithm behavior. Run `python ../verify_http.py` to execute the developer category HTTP smoke checks.

## Security and limits
Loopback-only Python demo server. No external requests, credentials, or persistent user data. Request JSON and algorithm inputs are bounded; data is rendered as text; CSP and no-store headers. This is an undeployed local prototype, not a production hardened service. Use synthetic data.
