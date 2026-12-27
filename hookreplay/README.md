# 🔄 HookReplay
**Replay without risk.** A zero-dependency, local-first synthetic webhook quality laboratory.
 
Created for **Gauri Gandhi** · AI-assisted portfolio prototype.
 
## ✨ Features
- Paste synthetic JSON and map nested input paths into output fields.
- Check required fields before simulated delivery.
- Rehearse 503 retries with exponential delay annotations (no waiting or live outbound requests).
- Suppress duplicate idempotency keys and see the last 100 attempts in memory.
- Responsive theme switcher between light and dark.
 
## 🚀 Run
Python 3.10+ is sufficient; no packages, API keys, or paid subscriptions.
 
```bash
python server.py
```
Open http://127.0.0.1:8080 while the process is running. Use the built-in sample, change the failure count, and replay with the same key to check deduplication.
 
## 🧩 Architecture
Browser form → JSON HTTP POST /api/run → payload mapping → required-field check → retry simulator → session history.
 
Python standard library ThreadingHTTPServer, HTML/CSS, vanilla JavaScript.
 
## 🧪 Tests
```bash
python -m unittest discover -s test -v
```
Tests cover mapping, retry status, duplicate suppression, exhaustion, missing fields and actual localhost API responses.
 
## 🔒 Scope
Simulation only: no real webhooks, provider integrations, external requests, or live AI. History and idempotency state reset at server restart; a bounded in-memory key set avoids unbounded memory use. This lab is bound to loopback and is not a hardened production hosting service. Use synthetic data only.
