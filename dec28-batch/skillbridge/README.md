# SkillBridge

**Personal portfolio prototype by Gauri Gandhi, built with AI assistance.** Not client work or a deployed product.

Compare your own skill levels against a role checklist and make a prioritized study plan.

## Run locally
Python 3.10+ (standard library only).
```sh
python app.py --port 8093
```
Open http://127.0.0.1:8093. A synthetic example loads automatically. Choose **Map skill gaps**, inspect the structured table, and export JSON if needed.

## Design and architecture
Distinct stairs-inspired mark, responsive layout, keyboard-operable controls, light/dark theme, and a frontend that POSTs bounded JSON to a Python HTTP service. The backend performs local computation; results are displayed with DOM text nodes. No external network, AI API, accounts, telemetry, or external dependencies. Only synthetic data is included; the server is loopback-only and rejects foreign Host/Origin headers. Inputs are in memory and export is initiated by the user.

## Method and limitations
Exact normalized skill-name comparison and simple ordinal gaps; not a recruitment or qualification prediction.
Results are review aids rather than validated decisions. No production deployment/authentication is provided. Never expose this prototype directly to the Internet or paste confidential data.

## Verification
```sh
python -m unittest -v
```
Includes unit tests and real HTTP checks for analysis, invalid input, foreign origins/hosts, input limits and static asset allowlist.
