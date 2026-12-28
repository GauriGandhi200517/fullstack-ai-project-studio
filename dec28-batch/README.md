# December 28 — Additional Full-Stack Project Batch

**Gauri Gandhi · AI-assisted personal portfolio prototypes**

Twenty independently named applications with real local Python computation and responsive HTML/CSS/JavaScript interfaces. The examples are synthetic, no paid APIs or credentials are needed, and the source is not a claim of client work, production readiness, or live hosted deployment.

Each project folder contains its source, local setup instructions and tests. The sample-result cover visualizes computed values from the supplied test fixture; it is not a screenshot or production metric. **136/136 local automated unit and HTTP checks passed on December 28.**

| Project | Category | What it does | Tests | Evidence |
| --- | --- | --- | --- | --- |
| [CashFlowCanvas](cashflowcanvas/) | Business | Model how collections and expenses affect monthly cash balance. Adjust opening cash in an illustrative scenario. | 7/7 | [Sample output](cashflowcanvas/sample-results.jpg) |
| [FreightLens](freightlens/) | Business | Prioritize shipment exceptions with explainable scoring from delay, temperature deviation, and current status. | 6/6 | [Sample output](freightlens/sample-results.jpg) |
| [LeaseLedger](leaseledger/) | Business | Order simulated maintenance tickets by issue category, urgency and days open; surface requests requiring human escalation. | 6/6 | [Sample output](leaseledger/sample-results.jpg) |
| [ReturnReason](returnreason/) | Business | Categorize synthetic ecommerce returns by transparent keyword rules. Inspect the matched evidence and review ambiguous notes. | 6/6 | [Sample output](returnreason/sample-results.jpg) |
| [ServiceScope](servicescope/) | Business | Compare service-ticket demand with staffed hours, identify queue shortfalls and simulate staffing adjustments. | 6/6 | [Sample output](servicescope/sample-results.jpg) |
| [ApiLatencyLab](apilatencylab/) | Developer | Compare baseline and candidate latency samples using nearest-rank percentiles, failure rates and a clear regression threshold. | 7/7 | [Sample output](apilatencylab/sample-results.jpg) |
| [ConfigHarbor](configharbor/) | Developer | Compare two synthetic JSON configurations, flag added/removed paths and type changes, and inventory missing required keys. | 7/7 | [Sample output](configharbor/sample-results.jpg) |
| [DiffDigest](diffdigest/) | Developer | Paste a unified diff and turn the patch into a structured, explainable review brief without executing code. | 7/7 | [Sample output](diffdigest/sample-results.jpg) |
| [JobQueueLab](jobqueuelab/) | Developer | Model a single-worker FIFO queue with explicit arrival times, simulated failed attempts and deterministic retry backoff. | 7/7 | [Sample output](jobqueuelab/sample-results.jpg) |
| [TestMatrix](testmatrix/) | Developer | Map synthetic requirements to test conditions and find missing scenarios or conditions that only have failing or blocked tests. | 7/7 | [Sample output](testmatrix/sample-results.jpg) |
| [FeedbackFolio](feedbackfolio/) | Knowledge | Turn small collections of feedback into interpretable theme counts and tone cues. | 9/9 | [Sample output](feedbackfolio/sample-results.jpg) |
| [MeetingMint](meetingmint/) | Knowledge | Review and organize meeting action items without a cloud transcript or AI subscription. | 9/9 | [Sample output](meetingmint/sample-results.jpg) |
| [ResearchRadar](researchradar/) | Knowledge | Cluster short research abstracts using local TF-IDF and cosine similarity. No fabricated papers or online calls. | 9/9 | [Sample output](researchradar/sample-results.jpg) |
| [SkillBridge](skillbridge/) | Knowledge | Compare your own skill levels against a role checklist and make a prioritized study plan. | 9/9 | [Sample output](skillbridge/sample-results.jpg) |
| [SourceTrail](sourcetrail/) | Knowledge | Map each claim to a supplied citation and excerpt. Spot missing evidence before a draft goes out. | 9/9 | [Sample output](sourcetrail/sample-results.jpg) |
| [EventWeave](eventweave/) | Everyday | Flags overlapping sessions in the same venue and assigns whole guest parties to the first available table using a deterministic seating heuristic. No invitations, notifications or bookings. | 5/5 | [Sample output](eventweave/sample-results.jpg) |
| [FixNest](fixnest/) | Everyday | Sorts maintenance tasks by due date, flags overdue and upcoming work, and calculates a repeat date for completed tasks. No diagnostic or repair instructions. | 5/5 | [Sample output](fixnest/sample-results.jpg) |
| [HabitOrbit](habitorbit/) | Everyday | Computes current and best daily streaks and completion ratios across check-ins. Missing dates interrupt streaks. It is a gentle planning tool, not a clinical or mental-health assessment. | 5/5 | [Sample output](habitorbit/sample-results.jpg) |
| [MealMap](mealmap/) | Everyday | Ranks meal ideas from a small built-in recipe ingredient list and flags entries with approaching or past dates. Dates do not determine food safety; use ordinary safety guidance. | 5/5 | [Sample output](mealmap/sample-results.jpg) |
| [TravelPocket](travelpocket/) | Everyday | Calculates estimated itinerary costs and budget headroom using exact decimal currency, and tracks your packing progress. No bookings, live prices or currency conversion. | 5/5 | [Sample output](travelpocket/sample-results.jpg) |

## Local setup
Follow each project README. Keep the development servers bound to loopback; do not expose them directly to the Internet.
