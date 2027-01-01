# Gauri Gandhi — Jan 1 Portfolio Studio

24 distinct AI-assisted independent personal portfolio prototypes. Each workflow uses its own deterministic Python engine with editable synthetic inputs, responsive frontend and theme options. No client or production work is claimed. This repository contains only the selected 24 workflows.

## Start locally

Python 3.11+ (standard library only):

    python serve.py --port 8090

Open http://127.0.0.1:8090/ and select a workflow. For local route verification run python -m unittest -v test_integrated.py (Node required for JS syntax checks).

## Verification and deployment

All 417 actual localhost HTTP responses and four integration test methods passed, including original exact synthetic output, linked assets, fixture reads, malformed JSON, wrong Origin/Host, duplicate keys, oversized payload, and static route checks. Another 72 HTTP requests to excluded workflows returned 404. Real browser rendering and public HTTPS have not yet been verified.

Only explicitly allowlisted web routes, no arbitrary file serving, no storage or integrations, no model calls, keys, or paid API. Server uses bounded requests, timeouts, and concurrency, same-origin restrictions, security headers, and explicit domain shape validation. Synthetic data only: do not submit private/customer data.

Public hosting uses a verified free HTTPS service with APP_ORIGIN or RENDER_EXTERNAL_URL and host-provided PORT, command python serve.py --render, health /health. Keep local mode loopback-only. Do not advertise a live URL until public HTTPS is verified.

## Workflows

### Business
- **ConsentLedger** — Review dated consent-grant and withdrawal evidence by contact and purpose, with no-evidence gaps explicitly surfaced. Route: /business/apps/consent-ledger.
- **TouchpointWeight** — Compare deterministic first-touch, last-touch, linear and position-based attribution on ordered synthetic conversion paths. Route: /business/apps/touchpoint-weight.
- **AccountCanopy** — Validate an account hierarchy, aggregate probability-weighted opportunities through its parent chain and reveal unassigned account owners. Route: /business/apps/account-canopy.
- **CostCenterSplit** — Allocate a shared expense pool across cost centers by explicit driver weights, preserving every cent with largest-remainder allocation. Route: /business/apps/cost-center-split.

### Eng
- **PageChain** — Reconcile a captured cursor-paginated API response against expected record IDs, catching missing, repeated and unexpected records plus cursor loops. Route: /eng/apps/page-chain.
- **StructLayout** — Model sequential C-like struct alignment with explicit field sizes, power-of-two alignments and optional packed layout, exposing offsets and internal or trailing padding. Route: /eng/apps/struct-layout.
- **QueryDepth** — Estimate a nested API selection workload by multiplying list bounds down field branches and accumulating weighted cost against a stated budget. Route: /eng/apps/query-depth.
- **ContractDiff** — Compare flat before/after API request or response field contracts for type, presence and nullability compatibility shifts. Route: /eng/apps/contract-diff.

### Ml
- **DecisionTariff** — Compare maximum-probability choices with expected-loss-minimizing actions using supplied calibrated probabilities and cost matrix. Route: /ml/apps/decision-tariff.
- **ResidualPulse** — Compute residual accuracy summaries and lag autocorrelations to spot serial dependence in supplied forecasts. Route: /ml/apps/residual-pulse.
- **CoalitionCredit** — Evaluate exact Shapley feature contributions for supplied complete coalition scores, using transparent enumeration. Route: /ml/apps/coalition-credit.
- **AxisRotate** — Perform closed-form two-dimensional covariance PCA and show loadings, variance share and projected coordinates. Route: /ml/apps/axis-rotate.

### Ops
- **ContainerLoop** — Reconstruct completed and outstanding returnable-container circulation cycles from synthetic checkout and return events. Inspect duration and invalid transitions. Route: /ops/apps/container-loop.
- **QueueCrew** — Explore synthetic service demand and agent-count scenarios using Erlang C queueing probabilities, waiting times and target attainment. Route: /ops/apps/queue-crew.
- **SlotRank** — Explore greedy storage assignment based on declared pick frequency, zone compatibility, slot capacity and distance, with transparent unassigned items. Route: /ops/apps/slot-rank.
- **CasePackLedger** — Reconcile integer unit-of-measure quantities with declared case and pallet counts, showing full-pallet/residual-case/loose decomposition and rounding extras. Route: /ops/apps/case-pack-ledger.

### Learning
- **CreditEquiv** — Audit hypothetical curriculum bucket requirements using individually accepted, non-double-counted course credits. Route: /learning/apps/credit-equiv.
- **ArgumentLattice** — Inspect explicit supports/challenges links between synthetic claims and flag circular support paths without judging truth. Route: /learning/apps/argument-lattice.
- **SpanReview** — Compare exact annotation ranges, label differences and unique covered Unicode characters for synthetic text. Route: /learning/apps/span-review.
- **MethodMatrix** — Trace explicit research questions to measures, data sources and methods and identify incomplete mapping coverage. Route: /learning/apps/method-matrix.

### Design
- **PrintFold** — Lay out signature sheet-front and sheet-back page numbers for folded booklets; account for blank padding and binding direction. Route: /design/apps/printfold.
- **RasterPress** — Calculate physical print bleed dimensions, required pixel sizes, and effective resolution for original versus rotated artwork. Route: /design/apps/rasterpress.
- **CaptionSpan** — Audit manually supplied subtitle timing for overlapped cues, durations and characters-per-second against chosen review thresholds. Route: /design/apps/captionspan.
- **BrandLexicon** — Inspect approved copy variants for literal occurrences of manually supplied deprecated terminology; suggest reviewer-approved preferred terms. Route: /design/apps/brandlexicon.
