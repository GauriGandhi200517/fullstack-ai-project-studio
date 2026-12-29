# Dec 29 — 20 local portfolio apps

Twenty distinct runnable Python/JavaScript source prototypes. Each addresses a different workflow; all examples are synthetic and calculations are deterministic. Developed with AI assistance, not client work. This is **public source code**, not a live or production-ready deployment. No paid service or API key is required.

## How to run
Open the selected app folder and follow its README. Use Python 3.10+ (standard library) and the listed command. Open the loopback address shown, then edit the synthetic sample and run the workflow. Stop with Ctrl+C. Do not publish these development servers to the internet, change the host binding, or enter private data.

## App index
| App | Purpose | Start command | Port |
|---|---|---|---:|
| [ClassBalance Studio](dec29-data/classbalance-studio/README.md) | Group-safe train/test splitting and class coverage auditing. | `python app.py` | 8000 |
| [MetricMosaic](dec29-data/metricmosaic/README.md) | Threshold sweeps, confusion matrix and calibration metrics from supplied predictions. | `python app.py` | 8000 |
| [DriftQuartz](dec29-data/driftquartz/README.md) | Reference-bin PSI and Jensen–Shannon distribution drift analysis. | `python app.py` | 8000 |
| [FoldLedger](dec29-data/foldledger/README.md) | Time-series rolling or expanding validation folds and naive baseline errors. | `python app.py` | 8000 |
| [MarginTally](dec29-business/MarginTally/README.md) | Product contribution margin scenarios with discounts, returns and channel costs. | `python server.py --port 8000` | 8000 |
| [RouteWindow](dec29-business/RouteWindow/README.md) | Synthetic customer-visit schedules constrained by service duration and availability windows. | `python server.py --port 8000` | 8000 |
| [RenewalCanvas](dec29-business/RenewalCanvas/README.md) | Recurring-expense projections and cancellation-notice deadlines. | `python server.py --port 8000` | 8000 |
| [PurchaseGrid](dec29-business/PurchaseGrid/README.md) | Supplier bid eligibility filtering and explainable weighted comparison. | `python server.py --port 8000` | 8000 |
| [RegexHarbor](dec29-dev/RegexHarbor/README.md) | Bounded fixed-width pattern tester with match positions and supported syntax. | `python server.py --port 8765` | 8765 |
| [CacheClock](dec29-dev/CacheClock/README.md) | Deterministic TTL/LRU cache trace with cold, expired and capacity misses. | `python server.py --port 8765` | 8765 |
| [LicenseLedger](dec29-dev/LicenseLedger/README.md) | Supplied package license inventory with missing and complex SPDX entries flagged. | `python server.py --port 8765` | 8765 |
| [PayloadLens](dec29-dev/PayloadLens/README.md) | Raw and compact UTF-8 JSON byte sizes and field-level contributions. | `python server.py --port 8765` | 8765 |
| [RecallGarden](dec29-research/recallgarden/README.md) | Spaced-repetition schedule from explicit self-ratings and next-due dates. | `python server.py --host 127.0.0.1 --port 8000` | 8000 |
| [SurveyPulse](dec29-research/surveypulse/README.md) | Likert-response distributions and missingness summaries. | `python server.py --host 127.0.0.1 --port 8000` | 8000 |
| [ExperimentForge](dec29-research/experimentforge/README.md) | Seeded, blocked randomized assignment of synthetic experiment units. | `python server.py --host 127.0.0.1 --port 8000` | 8000 |
| [DependencyRibbon](dec29-workflow/dependency-ribbon/README.md) | Project dependency validation, critical path and task slack. | `python app.py --port 8000` | 8000 |
| [SprintScope](dec29-workflow/sprint-scope/README.md) | Capacity-based sprint commitment with reserve and spillover. | `python app.py --port 8000` | 8000 |
| [LogWindow](dec29-quality/LogWindow/README.md) | Synthetic log count time-window baseline and burst flags, with no causal diagnosis. | `python server.py --port 8765` | 8765 |
| [ReleaseRollout](dec29-quality/ReleaseRollout/README.md) | Advisory canary simulation on hypothetical aggregate error rates and explicitly bounded rollout schedules. | `python server.py --port 8765` | 8765 |
| [StorageBudget](dec29-quality/StorageBudget/README.md) | Synthetic storage inventory, age-retention what-if and capacity projection without file deletion. | `python server.py --port 8765` | 8765 |

Each app includes source and unit tests. Source-only release: private account inventory, internal QA/portfolio handoff files, and render-preview images are excluded.

## Fresh source verification
All 20 app test suites passed (290 unit and embedded local HTTP tests). The developer category passed 44 additional loopback HTTP smoke checks. Tests exercised actual HTTP endpoints and computed results; no public hosting or real-browser visual QA is claimed. Run `python -m unittest discover -v` inside each app to repeat the tests. For the developer category, also run `python dec29-dev/verify_http.py` from this directory.
