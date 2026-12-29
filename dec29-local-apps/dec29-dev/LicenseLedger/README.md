# LicenseLedger

Personal portfolio project developed with AI assistance.

Review your supplied package metadata, normalize common license aliases, and identify missing or complex entries. It does not make compatibility or legal recommendations.

## Run locally
Requires Python 3.10+ and a modern browser. No paid API or dependency. Run `python server.py --port 8765` and open http://127.0.0.1:8765/.

## Workflow
Load example, edit inputs, Analyze, inspect computed metrics and table, export JSON. Choose light or dark theme.

Paste an array of package objects with name, version and license. Exact known identifiers are recognized from a deliberately small built-in list; SPDX expressions and unrecognized values need manual review.

## Testing
`python -m unittest -v test_engine` tests independent algorithm behavior. Run `python ../verify_http.py` to execute the developer category HTTP smoke checks.

## Security and limits
Loopback-only Python demo server. No external requests, credentials, or persistent user data. Request JSON and algorithm inputs are bounded; data is rendered as text; CSP and no-store headers. This is an undeployed local prototype, not a production hardened service. Use synthetic data.
