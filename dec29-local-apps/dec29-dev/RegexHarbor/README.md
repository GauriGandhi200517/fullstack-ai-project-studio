# RegexHarbor

Personal portfolio project developed with AI assistance.

A fixed-width regex subset with explicit supported features and character-level match spans. Review how a pattern behaves before carrying it into a production tool.

## Run locally
Requires Python 3.10+ and a modern browser. No paid API or dependency. Run `python server.py --port 8765` and open http://127.0.0.1:8765/.

## Workflow
Load example, edit inputs, Analyze, inspect computed metrics and table, export JSON. Choose light or dark theme.

Fixed-width literals, ., ASCII classes [A-Z], [0-9], [abc], escapes \d, \w, \s and start/end anchors ^ $. Repetition, groups, alternation and backreferences are rejected.

## Testing
`python -m unittest -v test_engine` tests independent algorithm behavior. Run `python ../verify_http.py` to execute the developer category HTTP smoke checks.

## Security and limits
Loopback-only Python demo server. No external requests, credentials, or persistent user data. Request JSON and algorithm inputs are bounded; data is rendered as text; CSP and no-store headers. This is an undeployed local prototype, not a production hardened service. Use synthetic data.
