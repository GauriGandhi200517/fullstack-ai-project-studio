# Thirty distinct Python portfolio demos — live on Render

This is a separate, expanded successor to the four- and twenty-app bundles. All thirty December 28 projects use actual, separate Python engines and existing distinct frontends. A single small stateless ASGI service exposes one path per application, avoiding thirty separate compute quotas. It does not call external AI or data providers, databases or paid services. There are no keys or accounts in the bundle. Live as of December 29, 2026: **[Open all 30 demos](https://fullstack-ai-project-studio.onrender.com/)**. One $0/month Render Free service. Demo inputs only; no private information.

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
Tested with Python 3.12.16 and pinned packages already installed locally. ClockHarbor additionally needs the IANA timezone database available to Python zoneinfo (available and validated locally; verify on the eventual provider, including its DST handling). Render's clean dependency installation and Python 3.14.10 build succeeded. Install in a fresh virtual environment. Do not expose a local server to the internet.

```sh
python -m venv .venv
# Activate the environment for your OS.
python -m pip install -r requirements.txt
python -B -m unittest -v test_adapter
python -B http_smoke.py
python -B serve.py
```

Open http://127.0.0.1:8088/ locally. The private fixtures contain synthetic sample requests extracted from each original UI/sample and expected responses calculated directly from the original analyzer source, not the adapter copies. The ten newer apps were independently rerun against their unmodified original modules and their original saved sample-result files, with exact agreement. All thirty actual loopback HTTP POST responses matched those references, all thirty UI pages/scripts and assets loaded over HTTP, and source-file requests returned 404. Eight adapter/security tests passed, including exact-host policy, foreign/missing Origin denial, route traversal and source blocking, per-app input bounds, 512 KiB response cap, shared 60/minute rate cap and concurrent-request cap of two. Production browser QA verified CashFlowCanvas: changing opening cash from 15,000 to 20,000 changed closing cash from 32,000 to 37,000 and lowest cash from 8,000 to 13,000. On December 29, all 30 public HTTPS pages returned 200 and the 30 analysis responses exactly matched the original engine reference fixtures; `/health` returned 200, direct source access returned 404 and a foreign Origin returned 403. Other visual UI/download workflows have not all been individually exercised. These are not production security or exhaustive tests.

## Hosting: Render Free Web Service
Official references:
- https://render.com/docs/free
- https://render.com/docs/web-services
- https://render.com/docs/environment-variables
- https://render.com/docs/health-checks
- https://render.com/docs/blueprint-spec
- https://render.com/pricing
- https://render.com/docs/python-version

Deployed with owner approval in the existing Render Hobby workspace without a payment method, using the already-public Git repository and the isolated `live-ready-dec28-30` directory. Branch `main`, Python 3, build `python -m pip install -r requirements.txt`, start `python serve.py --render`, `/health` check. Free instance; auto-deploy Off. The production source commit was `d9bf915df77701f4c831b6dc9568fb1b3dce108e`. Render supplies PORT and the service hostname; HTTPS is terminated at its edge. No custom domain, databases, disks, keepalive pings, cron or paid services.

As researched: free workspaces share 750 compute hours/month; free service sleeps after 15 minutes idle and can take approximately a minute to start. Hobby plan lists shared 5 GB outbound bandwidth and 500 build minutes/month. Paid overages may occur if payment method and billing limits allow them; absent payment method, usage limits may suspend service/builds. Verify the current actual dashboard limits. Thirty apps share one service and its resource/rate limits; CPU and memory are shared across all routes, and this has not been load-tested against Render’s free instance constraints. A small local sample check is not a capacity benchmark. Concurrent or larger workloads may receive 429 or time out; no throughput or uptime guarantee. free hosting is a prototype, not an uptime guarantee.

Hugging Face Basic CPU compute Spaces currently require a paid plan for creation; static spaces cannot execute a Python backend. GitHub Pages is static-only. Cloudflare Python Workers free CPU allowance of 10 ms/request is not validated for these analyzers; no fallback using it has been implemented.

## Security and remaining limits
Static file allowlist and strict paths; no source or reference fixtures served. Explicit host validation, same-origin-only POST, no cross-origin permissions, no persistent input storage, no provider keys, no external calls, body limits preserving original 32 KiB/64 KiB or 120,000-byte limits, response and concurrency limits, 5-second body read timeout, strict CSP and security headers, generic input errors, no application access log. Host may process and retain request metadata. Use synthetic data only. Global rate/state limits are per process and reset on restart; they do not constitute DDoS protection. Provider-managed HTTPS and health check compatibility were verified on December 29. This is neither a production security guarantee nor a formal penetration test. 
