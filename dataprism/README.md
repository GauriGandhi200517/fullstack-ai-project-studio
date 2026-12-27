# 💎 DataPrism — Data Quality Lab
**Gauri Gandhi · AI-assisted portfolio prototype**

Profile, investigate and clean structured CSV data with a responsive dashboard and actual robust numerical statistics. Includes CSV upload, demo fixture, exact duplicate detection, missing cell counts, distinct and median statistics, modified Z-score/MAD or IQR fallback, cleaning preview and downloadable CSV.

## Getting started
Python 3.10+ only. No external dependencies, paid services, API keys or database setup.
```bash
python app.py
python -m unittest -v
```
Open http://127.0.0.1:8052 while the server runs. Change the port using `--port`.

## How it works
HTML/CSS/JavaScript → local HTTP JSON API → Python CSV parser/statistics → profile and transformation report. The cleaning recipe removes selected rows first, then calculates medians on retained data. Uploaded records are processed in memory and not persisted. Browser remembers appearance separately.

## Limits
Maximum 2 MB, 10,000 data records, 100 columns. Exact duplicates match all cells; missing tokens include blank, NA, N/A, null, none. Outliers are statistical candidates, not errors; numeric detection requires every nonmissing value to be finite. Constant or sparse distributions may not produce a flag. For spreadsheet safety, exported text starting with formula operators or leading control characters is prefixed with an apostrophe; finite numeric values retain their signs. Inspect untrusted files before opening in any spreadsheet. Prototype for local demonstration, not a production multi-user service.

## Screenshot
![DataPrism dashboard](docs/dashboard.png)

[Mobile dark theme](docs/mobile-dark.png)
