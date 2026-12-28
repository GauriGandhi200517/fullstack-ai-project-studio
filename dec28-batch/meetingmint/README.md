# MeetingMint

**Personal portfolio prototype by Gauri Gandhi, built with AI assistance.** Not client work or a deployed product.

Review and organize meeting action items without a cloud transcript or AI subscription.

## Run locally
Python 3.10+ (standard library only).
```sh
python app.py --port 8092
```
Open http://127.0.0.1:8092. A synthetic example loads automatically. Choose **Extract action list**, inspect the structured table, and export JSON if needed.

## Design and architecture
Distinct bars-inspired mark, responsive layout, keyboard-operable controls, light/dark theme, and a frontend that POSTs bounded JSON to a Python HTTP service. The backend performs local computation; results are displayed with DOM text nodes. No external network, AI API, accounts, telemetry, or external dependencies. Only synthetic data is included; the server is loopback-only and rejects foreign Host/Origin headers. Inputs are in memory and export is initiated by the user.

## Method and limitations
Structured action-note extraction via regular expressions; not free-form transcription or an LLM. Dates and owners require human confirmation.
Results are review aids rather than validated decisions. No production deployment/authentication is provided. Never expose this prototype directly to the Internet or paste confidential data.

## Verification
```sh
python -m unittest -v
```
Includes unit tests and real HTTP checks for analysis, invalid input, foreign origins/hosts, input limits and static asset allowlist.
