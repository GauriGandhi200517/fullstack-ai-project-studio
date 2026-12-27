# ⧓ ReconLoom — Ledger review workbench

Original full-stack reconciliation prototype for **Gauri Gandhi** (AI-assisted development).

## Start locally
Python 3.10+, no third-party packages.

```bash
python app.py
# Browser: http://127.0.0.1:8001
python -m unittest -v
```

## Workflow
Import two CSVs with `id,date,amount,reference`; each is limited to 500 rows. Alternatively use the bundled synthetic demo. The server validates date and exact decimal amounts, proposes exact-amount, ≤7-day matches, then scores date closeness and reference similarity. Candidates sharing an invoice or payment are marked ambiguous. Users manually approve pairs; conflicts are prevented in the UI and validated again at export. Unmatched records are shown separately. Export only manually approved pairs as CSV.

## Stack
Vanilla responsive HTML/CSS/JavaScript; local-only Python standard-library HTTP server; decimal arithmetic and explainable sequence similarity. Theme preference is stored locally; ledger data and selections remain in the current page session. No database or remote model required.

## Limits
Not an accounting system or financial advice, never sends or initiates payments. Synthetic examples, single currency presumed; no partial settlements, foreign exchange, taxes, batch reconciliation or production authorization. Ranking is deterministic, not generative AI; review remains essential. Server binds loopback; no public deployment included.

No external fonts, analytics, trackers, personal data collection or legal/compliance claims. All supplied ledger or inventory data is processed locally; use synthetic or authorized records only.
