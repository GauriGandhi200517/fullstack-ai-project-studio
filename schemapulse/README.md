# 💠 SchemaPulse
**Catch breaking changes before release.** An explainable contract-diff workspace for API developers.
 
Created for **Gauri Gandhi** · AI-assisted portfolio prototype.
 
## ✨ Features
- Compare two user-pasted JSON Schema or OpenAPI JSON revisions.
- Explain potential compatibility issues: new required fields, type changes, narrowed enums and numeric/string/array bounds, removed operations, required parameters and request media changes.
- Review named schema removal, response status changes and changed references.
- Generate readable regression-test suggestions and export a JSON report.
- Mobile-friendly light/dark interface, built-in example.
 
## 🚀 Run
Python 3.10+, no paid tools or dependencies.
 
```bash
python server.py
```
Open http://127.0.0.1:8080 while the process is running. Load the demo, compare revisions, and download the report.
 
## 🧩 Architecture
Browser revision editors → JSON HTTP POST /api/run → deterministic change rules → findings with test suggestions → browser export.
 
Python standard-library HTTP backend, HTML/CSS, vanilla JavaScript.
 
## 🧪 Tests
```bash
python -m unittest discover -s test -v
```
Unit tests evaluate enum narrowing, required fields and endpoint removal. Integration test exercises the local HTTP API.
 
## 🔒 Scope
No remote schema fetching, external credentials, provider requests, or live AI. The rule engine is deliberately scoped and not a complete JSON Schema/OpenAPI validator: composition, response-body schema variance, reference resolution, formats, regular expressions, security schemes and full semantic compatibility require further review. Suggested tests are descriptions, not executed contract tests. This app binds to loopback, not a hardened public deployment.
