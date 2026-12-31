# Gauri Gandhi — Dec 31 Portfolio Studio

24 independent, AI-assisted personal portfolio prototypes. Each project uses a bounded Python standard-library analysis engine and a responsive JavaScript interface. This single hub serves separate workflow routes, not 24 separate servers. It uses synthetic sample data only; no client work, external model inference, paid APIs or production service claims.

## Run locally

Python 3.11+ (no third-party dependencies).

    python serve.py --port 8090

Open http://127.0.0.1:8090/ and select a workflow. The hub links to group and individual routes. `routes.json` contains exact paths. `/health` reports the registered workflow count.

## Verification

Run `python -m unittest -v test_integrated.py` (Node.js also required for syntax checks). The suite verifies app routes, all linked assets, fixture reads, exact engine results, origin and Host guards, JSON validation and bounds, static allowlisting and syntax. This source package is a local verified prototype, not proof of public deployment.

## Security and deployment

Only explicitly registered routes and 24 approved slugs are served. There is no arbitrary file serving, database, credential collection, external network request, paid API, or arbitrary command execution. Inputs are bounded, duplicate JSON keys and non-finite values rejected, and a bounded worker pool limits concurrency. Same-origin assets and script only; use synthetic/nonconfidential inputs. Computed bounded inline styling is allowed on selected pages. Local mode binds loopback only.

Render-compatible start: set the host's verified HTTPS origin in `APP_ORIGIN` or allow Render's `RENDER_EXTERNAL_URL`, and use `python serve.py --render` with the provided `PORT`. Health: /health. Do not expose the local development mode. Verify actual HTTPS deployment before advertising a live URL.

## Workflows

### Business
- **RevenueBridge** — Reconcile recurring revenue by lifecycle event and visualize the movement from opening to closing balance. This is an illustrative management metric, not accounting advice. Route: `/business/apps/revenue-bridge`.
- **InvoiceMatch3** — Compare a synthetic purchase-order line, receipt and invoice. Surface unmatched quantities and price discrepancies without authorizing payment. Route: `/business/apps/invoice-match3`.
- **SubscriptionPrism** — Illustrate a mid-cycle upgrade or downgrade using calendar-day fractions and per-plan monthly amounts. Actual provider billing may differ. Route: `/business/apps/subscription-prism`.
- **CapacityCost** — Allocate an illustrative operating expense pool by observed task minutes and available productive capacity; reveal allocated and unused-capacity cost. Does not measure worker performance. Route: `/business/apps/capacity-cost`.

### Design
- **TokenCascade** — Resolve a collection of explicitly supplied design-token aliases. Inspect terminal values, dangling references and alias cycles before exporting a design system. Route: `/design/apps/tokencascade`.
- **ColorDelta** — Compare user-supplied sRGB color pairs using CIE76 Euclidean distance in Lab (D65). Review RGB swatches and numerical differences; the threshold is user-defined, not a proof of perceptual or accessibility compliance. Route: `/design/apps/colordelta`.
- **AssetDelivery** — Estimate responsive image selection from supplied srcset candidates and viewport/device-pixel ratio assumptions. Generate width-descriptor srcset strings and a byte budget review; no downloads or real browser selection claim. Route: `/design/apps/assetdelivery`.
- **FormCopyLint** — Audit manually supplied form-field labels, required indicators, and error-message text against explicit structural checks. No language model, scoring of people or claim of semantic validation. Route: `/design/apps/formcopylint`.

### Dev
- **PatchPreview** — Safely rehearse a bounded sequence of JSON Pointer add, remove, replace and test operations. Review the resulting document and operation timeline without touching a file. Route: `/dev/apps/patchpreview`.
- **TokenBucket Atelier** — Inspect refill, token spending and accept/deny decisions over a synthetic single-client event timeline. Route: `/dev/apps/tokenbucket`.
- **TypeRoute** — Define a bounded TypeScript-style discriminated union and validate synthetic example objects against its required fields and primitive or array types; generate an inert type declaration. Route: `/dev/apps/typeroute`.
- **UnicodeContour** — Compare canonical and compatibility Unicode normalization forms, show escaped characters and code points, and inspect byte counts. Text is synthetic and never interpreted as code. Route: `/dev/apps/unicodecontour`.

### Learning
- **CitationOrder** — Audit a simple numbered reference list against inline [n] citations. Identify first-appearance sequence, missing records and uncited entries. Route: `/learning/apps/citation-order`.
- **RecallInterleave** — Order topic-labelled practice cards to minimize repeated adjacent topics; show the unavoidable minimum and reproducible shuffle. Route: `/learning/apps/recall-interleave`.
- **FormulaBalance** — Check dimensional equivalence of products and powers of named base dimensions; show residual exponent mismatches. Route: `/learning/apps/formula-balance`.
- **QuestionBlueprint** — Audit fictional assessment-question inventory against explicitly supplied topic/skill weighting targets. Report coverage gaps using question points, not student grades. Route: `/learning/apps/question-blueprint`.

### Ml
- **RankBlend** — Combine independent ranked recommendation lists through reciprocal rank fusion. Understand why a shared item moves up the combined list. Route: `/ml/apps/rank-blend`.
- **TextBayes** — Train a small multinomial naive Bayes classifier entirely from your synthetic labeled text examples. Route: `/ml/apps/text-bayes`.
- **ClusterSteps** — Watch Lloyd’s k-means algorithm alternate between assignment and centroid updates on editable 2-D coordinates. Route: `/ml/apps/cluster-steps`.
- **ConformalBand** — Construct a finite split conformal prediction interval from separately supplied calibration residuals, without a probabilistic distribution assumption. Route: `/ml/apps/conformal-band`.

### Operations
- **ParcelDim** — Calculate billable parcel weights with dimensional conversion, explicit rounding and illustrative tariffs. Compare physical versus dimensional billing without carrier quotes. Route: `/operations/apps/parcel-dim`.
- **WipRibbon** — Simulate a Kanban work-in-progress cap against an ordered stream of synthetic start/finish events. Expose blocked attempts, time spent under different loads and unfinished work without changing any real workflow. Route: `/operations/apps/wip-ribbon`.
- **BatchChangeover** — Compare sequence-dependent setup time for two supplied production plans with the same job mix and directional changeover matrix. Show exact transitions without optimizing or controlling production. Route: `/operations/apps/batch-changeover`.
- **DonationMatch** — Match distinct synthetic donated equipment kits to anonymous requirement slots by category, condition and required features. Compute a maximum-cardinality one-to-one match with a reviewable compatibility matrix; no contact, eligibility or real distribution. Route: `/operations/apps/donation-match`.

