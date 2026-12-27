# ◒ CartPulse — Inventory demand studio

An explainable inventory planning prototype for **Gauri Gandhi**, built with AI assistance.

## Start locally
Python 3.10+; zero third-party dependencies.

```bash
python app.py
# Open http://127.0.0.1:8000
python -m unittest -v
```

## Workflow
CSV → validation → trailing moving average → rolling holdout MAE → lead-time demand + 20% buffer → risk and suggested replenishment dashboard.

The bundled synthetic demo requires no account, token, or network. Import a CSV with columns `date,sku,units,stock`, one record per SKU per consecutive day. Stock means current units at end of each day. The last date's stock drives decisions. Adjust the 2–30 day trailing window and 1–90 day lead time. Each held-out prediction uses only preceding days.

## Architecture
Vanilla responsive HTML/CSS/JS, Python standard-library HTTP server, pure Python forecasting. Theme preference persists locally; sales data lives in the current browser view and is never saved by the server. The backend binds localhost only.

## Limitations
Moving-average statistical baseline, not a generative AI chatbot. No seasonality, supplier variability, margin, pending orders, authenticated multi-user service, or production deployment. The suggested quantities are illustrative planning signals, not financial advice. Synthetic demo only.

No external fonts, analytics, trackers, personal data collection or legal/compliance claims. All supplied ledger or inventory data is processed locally; use synthetic or authorized records only.
