# ▥ PolicyWeave
**An evidence-led document comparison studio** • Gauri Gandhi  
AI-assisted personal portfolio prototype.

Paste two versions of a policy or handbook to align clauses and review changes with source quotes. Mark review notes, filter changes, and download JSON. Light/dark themes and a synthetic demo included.

## Run
Requires Node.js 20+ and no dependencies or paid APIs.
```sh
npm test
npm start
```
Visit the local URL printed by your platform (default port 8080). Hosts can set PORT and HOST=0.0.0.0.

## Architecture
Browser forms → HTTP JSON API → sentence segmentation → exact matching → greedy token Jaccard alignment → review board → JSON export. Notes remain in the browser session and travel only in the export; inputs are transmitted to the app server but not stored by the application.

## Limits
This is rule-based NLP, not an LLM. Similar clauses may be misaligned; punctuation segmentation and greedy matching have limitations. Similarity is token overlap, not legal or semantic equivalence. Not legal advice. Avoid sensitive data on untrusted hosting. No authentication or shared/team storage.
