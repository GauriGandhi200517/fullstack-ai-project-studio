# ⟐ KnowGrid
**An evidence-first interactive knowledge graph** • Gauri Gandhi  
AI-assisted personal portfolio prototype.

Transform structured notes into an interactive graph by extracting supported subject–relation–object sentence patterns. Inspect exact source spans, search, confirm, correct relationship labels, add missing connections, remove mistakes, and export JSON. Includes sample notes and dark/light themes.

## Run locally
Requires Node.js 20+, no dependencies or paid services.
```sh
npm test
npm start
```
Default port 8081. Hosts can set PORT and HOST=0.0.0.0.

## Architecture
Browser notes → HTTP JSON API → pattern extraction → normalized entity deduplication → graph data → SVG canvas and evidence ledger → reviewed JSON export.

## Limits and privacy
Rule-based NLP, not an LLM. Supports simple explicit relationship verbs only; does not infer facts or resolve pronouns. Graph view is intended for small datasets. Source text is sent to the app server for processing but is not stored there; reviewed graph and notes are held in browser memory and exported together. The prototype has no authentication or long-term workspace storage. Use trusted hosting and non-sensitive notes.
