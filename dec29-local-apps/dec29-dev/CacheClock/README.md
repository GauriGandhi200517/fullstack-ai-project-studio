# CacheClock

Personal portfolio project developed with AI assistance.

Model TTL expiry and bounded LRU eviction over a synthetic request trace. Explain cold misses, expired keys, and capacity evictions without connecting to a real cache.

## Run locally
Requires Python 3.10+ and a modern browser. No paid API or dependency. Run `python server.py --port 8765` and open http://127.0.0.1:8765/.

## Workflow
Load example, edit inputs, Analyze, inspect computed metrics and table, export JSON. Choose light or dark theme.

Enter non-decreasing time_ms and key for each request. TTL in milliseconds applies from insertion, not refresh on hits. Capacity 1–1000.

## Testing
`python -m unittest -v test_engine` tests independent algorithm behavior. Run `python ../verify_http.py` to execute the developer category HTTP smoke checks.

## Security and limits
Loopback-only Python demo server. No external requests, credentials, or persistent user data. Request JSON and algorithm inputs are bounded; data is rendered as text; CSP and no-store headers. This is an undeployed local prototype, not a production hardened service. Use synthetic data.
