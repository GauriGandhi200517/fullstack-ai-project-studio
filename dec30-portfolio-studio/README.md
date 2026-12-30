# Gauri Gandhi – Dec 30 Portfolio Studio

24 selected, distinct, locally verified analytical portfolio prototypes, developed with AI assistance. Shared Python standard-library HTTP service; no paid API, credential or external network calls. Only synthetic/public test data. This source release is not itself a verified live deployment.

## Run

```sh
python serve.py --port 8080
```
Open http://127.0.0.1:8080/. Run `python test_integrated.py` (Node.js required only for syntax checks).

## Selected projects

- **CohortGauge** — Break binary prediction outcomes into cohort confusion matrices, true-positive and false-positive gaps.
- **LeakSieve** — Locate train, validation and test split overlap from supplied group IDs and exact fingerprints.
- **RetrievalScorecard** — Measure binary retrieval relevance using precision, recall, reciprocal rank and normalized discounted cumulative gain at k.
- **QuantilePrism** — Assess supplied lower/upper quantile forecasts against outcomes with coverage, interval width and pinball loss by segment.
- **FrameFocal** — Check centered-cover image crop math against a focal rectangle and protected safe margins. Coordinates are source pixel positions from the top-left.
- **AffinityMap** — Analyze pairwise card grouping similarity from synthetic participants. Use commas between cards and | between separate groups. Example: Home, Contact | Checkout, Cart.
- **FunnelTrace** — Compute retention and abandonment across sequential, synthetic opt-in funnels for multiple segments. Enter consecutive steps starting with one.
- **RoadmapSignal** — Rank synthetic feature ideas using reach, impact, confidence and effort. Evidence references are supplied by you. Scores are transparent, not AI-generated.
- **BiblioMerge** — Find normalized DOI or title/year duplicates and identifier conflicts. Review candidates before merging.
- **ScreeningCompass** — Screen literature against four explicitly supplied eligibility criteria; build a reproducible inclusion/exclusion reason ledger.
- **BranchPilot** — Model a research questionnaire's branching logic. Validate a synthetic answer path, find unreachable questions and unexpected responses.
- **PowerSketch** — Explore approximate two-independent-means sample sizes, with effect sensitivity, significance level, target power and recruitment attrition.
- **EscalationPulse** — Audit incident response and escalation deadlines from explicit timelines. Identify missed acknowledgment or level-2 escalation without reading production logs.
- **PackProof** — Cross-check package scan evidence against the order manifest, ignoring repeat serial scans while exposing shortages and overshipments.
- **ApproveGrid** — Simulate amount-based approval routing with date-scoped delegation, availability checks and a no-self-approval rule. No authorizations are actually issued.
- **DowntimePareto** — Rank downtime causes using explicit intervals and cumulative asset-minute shares. Detect overlapping stops rather than double-counting the same asset.
- **CovenantProof** — Track promised contract milestones, required evidence and deadlines; separate evidence-confirmed deliverables from late or missing records.
- **EntitleSync** — Identify over-provisioned or unused software seats, inactive assigned accounts, and duplicate assignments across licenses.
- **ReserveLedger** — Calculate remaining spend authority across cost center budgets, approved requisitions, posted invoices, and releases. Open reservations never count again as posted charges.
- **BatchTrace** — Trace which produced batches contain a supplied component lot through multi-step assembly. Identify direct and indirect exposure, with cycle and quantity checks.
- **SpecFixture** — Validate synthetic API request and response fixtures against a documented contract.
- **MigrationGraph** — Validate migration dependency graphs and plan deterministic dry-run application batches.
- **CookieFence** — Audit synthetic cookie metadata for session-cookie hardening rules.
- **MutationMatrix** — Calculate mutation testing evidence from an explicit supplied kill matrix.

## Free deployment

New free Python service only, build `python -m pip install -r requirements.txt`, start `python serve.py --render`, health `/health`, auto-deploy off. Requires an authorized hosting account with free capacity, exact HTTPS origin and post-deployment verification.

## Security boundaries

Exact route allowlists, fixed startup modules and static file paths, no URL-derived imports, no generic proxy, no external requests or redirects. Host is allowlisted; browser Origin is exact-match; foreign-origin POST is rejected. JSON requires one content length, content type, no transfer encoding, bounded bodies by app, duplicate/non-finite JSON rejection, depth and node caps, and domain-level validators. Bounded workers (6) and concurrent connections (12), socket timeouts, no request-body logging. No source, config environment or private file routes. Config endpoints expose only deliberate public synthetic demo schemas. HTML and scripts prefix original route literals at load time; no user data interpolated into HTML. CSP, no-store, nosniff, frame denial, permissions and referrer policies. Design pages alone retain their existing inline style allowance for fixed source-defined palette styling, never inline scripts.

This is a bounded educational portfolio demo. The adapter is not a production multi-tenant application or a substitute for penetration tests, account authentication, upstream abuse/rate controls, and production observability. Data pasted into a future public service would transit its host, so use synthetic/public examples, not client secrets or personal data.
