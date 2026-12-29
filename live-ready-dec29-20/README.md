# Gauri Gandhi — Dec 29 app demo hub

Twenty distinct, working, stateless portfolio prototypes developed with AI assistance. Original source is in [the public Dec 29 source commit](https://github.com/GauriGandhi200517/fullstack-ai-project-studio/tree/9351eee94d23536dcc5a62106b98343699a8cf39/dec29-local-apps). This hub adapts those source apps to one bounded ASGI service and keeps their individual interfaces, workflow editors, themes, calculations, charts and report downloads. **No client work, credential access, database writes, paid APIs or public deployment is claimed in this package.** Use synthetic data only.

## Run locally
Use Python 3.11+:
```sh
python -m pip install -r requirements.txt
python serve.py --port 8092
```
Open http://127.0.0.1:8092/. Each app has its own route. Run `python http_smoke.py` to start a temporary loopback instance and check all twenty pages, assets, sample computations, edited inputs, and security guards.

## Free Render deployment
Create a **new** Web Service in Render from this directory as its root; select free instance, Python runtime. Do not change another existing service. Use the exact pinned `requirements.txt`, `python -m pip install -r requirements.txt` build command, `python serve.py --render` start command and `/health` health path. The supplied `render.yaml` provides the same settings (automatic deployment disabled). The host is taken from Render's supplied RENDER_EXTERNAL_HOSTNAME; no manual token, secret or database required. Review plan/free-instance availability at creation; do not accept paid fallback. Free hosting can sleep, cold-start, be quota-limited, or become unavailable. External hosting and individual public URLs are **not verified** until actual deployment succeeds and the public health/page/API tests pass.
 
The deployment adapter intentionally does not serve the original development servers or Python source, fixture files or other directory contents. Paths and public assets are allowlisted; POST uses exact Host/Origin and JSON content type, strict JSON fields, body/depth/node limits, finite numeric validation and bounded global request/concurrency safeguards. No access log, request logging, cookies, auth, storage or external calls; only deterministic reference algorithms. HTTPS/HSTS enabled in Render mode. The public demo is for synthetic inputs, not confidential information, production data, real operational decisions or security scans. Local URL only is supported in local mode.

## Routes
- `/classbalance-studio/` — ClassBalance Studio: Group-safe train/test splitting and class coverage auditing.
- `/metricmosaic/` — MetricMosaic: Threshold sweeps, confusion matrix and calibration metrics from supplied predictions.
- `/driftquartz/` — DriftQuartz: Reference-bin PSI and Jensen–Shannon distribution drift analysis.
- `/foldledger/` — FoldLedger: Time-series rolling or expanding validation folds and naive baseline errors.
- `/margintally/` — MarginTally: Product contribution margin scenarios with discounts, returns and channel costs.
- `/routewindow/` — RouteWindow: Synthetic customer-visit schedules constrained by service duration and availability windows.
- `/renewalcanvas/` — RenewalCanvas: Recurring-expense projections and cancellation-notice deadlines.
- `/purchasegrid/` — PurchaseGrid: Supplier bid eligibility filtering and explainable weighted comparison.
- `/regexharbor/` — RegexHarbor: Bounded fixed-width pattern tester with match positions and supported syntax.
- `/cacheclock/` — CacheClock: Deterministic TTL/LRU cache trace with cold, expired and capacity misses.
- `/licenseledger/` — LicenseLedger: Supplied package license inventory with missing and complex SPDX entries flagged.
- `/payloadlens/` — PayloadLens: Raw and compact UTF-8 JSON byte sizes and field-level contributions.
- `/recallgarden/` — RecallGarden: Spaced-repetition schedule from explicit self-ratings and next-due dates.
- `/surveypulse/` — SurveyPulse: Likert-response distributions and missingness summaries.
- `/experimentforge/` — ExperimentForge: Seeded, blocked randomized assignment of synthetic experiment units.
- `/dependency-ribbon/` — DependencyRibbon: Project dependency validation, critical path and task slack.
- `/sprint-scope/` — SprintScope: Capacity-based sprint commitment with reserve and spillover.
- `/logwindow/` — LogWindow: Synthetic log count time-window baseline and burst flags, with no causal diagnosis.
- `/releaserollout/` — ReleaseRollout: Advisory canary simulation on hypothetical aggregate error rates and explicitly bounded rollout schedules.
- `/storagebudget/` — StorageBudget: Synthetic storage inventory, age-retention what-if and capacity projection without file deletion.

## Verified results

20/20 local HTTP workflows passed; 202 actual HTTP response checks. All 18 stored original sample results match exactly. The two workflow apps are independently checked against their original test assertions. Edited synthetic input changes the actual result for every app. All JavaScript sources parse successfully using Node. Tests are local; browser layout, Render cloud routing, live HTTPS service and external portfolio publication are not verified. See QA-HTTP.txt.
