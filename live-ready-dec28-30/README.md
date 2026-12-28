# Thirty distinct Python portfolio demos — deployment-ready, not deployed

This is a separate, expanded successor to the four- and twenty-app bundles. All thirty December 28 projects use actual, separate Python engines and existing distinct frontends. A single small stateless ASGI service exposes one path per application, avoiding thirty separate compute quotas. It does not call external AI or data providers, databases or paid services. There are no keys or accounts in the bundle. This has not been publicly deployed.

| Category | App paths |
|---|---|
| Business | /cash-flow-canvas/, /freight-lens/, /lease-ledger/, /return-reason/, /service-scope/ |
| Developer | /api-latency-lab/, /config-harbor/, /diff-digest/, /job-queue-lab/, /test-matrix/ |
| Everyday | /event-weave/, /fix-nest/, /habit-orbit/, /meal-map/, /travel-pocket/ |
| Knowledge | /feedback-folio/, /meeting-mint/, /research-radar/, /skill-bridge/, /source-trail/ |
| Specialty analysis | /choice-runoff/, /energy-window/, /lab-fit/, /readability-forge/, /space-pack/ |
| Data and utility | /clock-harbor/, /data-braid/, /sheet-nest/, /state-trail/, /version-lens/ |

The original project folders were left intact. This bundle copies only the original static UI, sample/spec assets and analysis logic. The UI URLs are relative to each app route, local-only language is corrected for hosted usage, and synthetic-data warnings are visible on each page. A directory index is at /.

## Run and test locally
Tested with Python 3.12.16 and pinned packages already installed locally. ClockHarbor additionally needs the IANA timezone database available to Python zoneinfo (available and validated locally; verify on the eventual provider, including its DST handling). A separate clean dependency installation/provider build remains unverified. Install in a fresh virtual environment. Do not expose a local server to the internet.

```sh
python -m venv .venv
# Activate the environment for your OS.
python -m pip install -r requirements.txt
python -B -m unittest -v test_adapter
python -B http_smoke.py
python -B serve.py
```

Open http://127.0.0.1:8088/ locally. The private fixtures contain synthetic sample requests extracted from each original UI/sample and expected responses calculated directly from the original analyzer source, not the adapter copies. The ten newer apps were independently rerun against their unmodified original modules and their original saved sample-result files, with exact agreement. All thirty actual loopback HTTP POST responses matched those references, all thirty UI pages/scripts and assets loaded over HTTP, and source-file requests returned 404. Eight adapter/security tests passed, including exact-host policy, foreign/missing Origin denial, route traversal and source blocking, per-app input bounds, 512 KiB response cap, shared 60/minute rate cap and concurrent-request cap of two. Browser interaction and visual testing have not been executed because the Chromium executable is missing in this cloud environment. Verify the UI and browser download workflow on an approved browser before external launch. These are not production security or exhaustive tests.

## Proposed hosting: Render Free Web Service
Official references:
- https://render.com/docs/free
- https://render.com/docs/web-services
- https://render.com/docs/environment-variables
- https://render.com/docs/health-checks
- https://render.com/docs/blueprint-spec
- https://render.com/pricing
- https://render.com/docs/python-version

Only after the owner wakes and explicitly authorizes named account/repository access: use an owner-approved Render Hobby workspace **without a payment method**, check actual remaining usage, verify available Python patch version and pinned dependencies. Put only the isolated code in an owner-approved private Git repo, connect just that repository and provision a single **Free** web service from the manifest. If Blueprint free provisioning is unsupported, use the same settings manually. Auto-deploy is disabled. Render supplies PORT and the service hostname; HTTPS is terminated at its edge. Verify health check, all thirty paths, genuine same-origin browser POST results, invalid origin refusal and no served source files before claiming any public live deployment. Never invent a URL. No custom domain, databases, disks, keepalive pings, cron or paid services.

As researched: free workspaces share 750 compute hours/month; free service sleeps after 15 minutes idle and can take approximately a minute to start. Hobby plan lists shared 5 GB outbound bandwidth and 500 build minutes/month. Paid overages may occur if payment method and billing limits allow them; absent payment method, usage limits may suspend service/builds. Verify the current actual dashboard limits. Thirty apps share one service and its resource/rate limits; CPU and memory are shared across all routes, and this has not been load-tested against Render’s free instance constraints. A small local sample check is not a capacity benchmark. Concurrent or larger workloads may receive 429 or time out; no throughput or uptime guarantee. free hosting is a prototype, not an uptime guarantee.

Hugging Face Basic CPU compute Spaces currently require a paid plan for creation; static spaces cannot execute a Python backend. GitHub Pages is static-only. Cloudflare Python Workers free CPU allowance of 10 ms/request is not validated for these analyzers; no fallback using it has been implemented.

## Security and remaining limits
Static file allowlist and strict paths; no source or reference fixtures served. Explicit host validation, same-origin-only POST, no cross-origin permissions, no persistent input storage, no provider keys, no external calls, body limits preserving original 32 KiB/64 KiB or 120,000-byte limits, response and concurrency limits, 5-second body read timeout, strict CSP and security headers, generic input errors, no application access log. Host may process and retain request metadata. Use synthetic data only. Global rate/state limits are per process and reset on restart; they do not constitute DDoS protection. Provider-managed HTTPS and health check compatibility have not been exercised. This is neither a production security guarantee nor a formal penetration test. 
