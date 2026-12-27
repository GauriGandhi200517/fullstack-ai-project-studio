# ✳ BriefBloom — Source-Grounded Editorial Studio

Portfolio concept for **Gauri Gandhi** · AI-assisted prototype, not a client engagement.

Turn a pasted factual brief into editable multi-channel plans. The backend uses transparent term-frequency extractive summarization and editorial templates for LinkedIn, Instagram, newsletters and X. It never calls a remote model or invents supporting facts. Tone is editorial guidance rather than automatic stylistic rewriting.

## Run for free
Requires Node.js 20+.
```sh
npm test
npm start
```
Open http://localhost:8080 (or use PORT environment variable).

## Architecture
Browser UI → HTTP JSON API → extractive ranker → evidence-linked platform templates → editable draft → Markdown export.

Responsive vanilla HTML/CSS/JS, Node HTTP backend, built-in test runner, no packages or external API. Inputs and theme are stored locally in the browser; edited results remain in the current page until exported. Synthetic example included.

## Limitations
Source selection is heuristic and not fact checking. Drafts are extracts, not polished AI copy. Review facts, claims, suitability and rights before publishing. No social posting or third-party integrations. Local prototype rather than a hosted service; don't enter sensitive or confidential content on shared devices.
