# 🧵 LabelLoom — Dataset Studio
**Gauri Gandhi · AI-assisted portfolio prototype**

A local full-stack machine-learning annotation workspace for synthetic product feedback. Review low-confidence items, assign labels, import JSON examples, and export a CSV. The real classifier learns from human annotations.

## Run / test
Requires Python 3.10+ (standard library only).
```bash
python app.py
python -m unittest -v
```
Open http://127.0.0.1:8051 while the server runs. Optional `--port` and `--db` flags change the local port and SQLite path.

## Architecture
Browser HTML/CSS/JS → local JSON HTTP API → SQLite → TF-IDF weighted multinomial naive Bayes. Predictions use smoothed counts and a normalized score; the uncertainty queue sorts the maximum class score ascending. The evaluation trains independently after holding out one example per class that has at least two labels. Dark/light theme is saved in browser storage. Input is limited to product feedback and fixed labels. No paid API, uploads to third parties, or network dependency.

## Limitations
The tiny synthetic fixture is a demonstration, not a benchmark. Scores are not calibrated; vocabulary is English alphanumeric; holdout accuracy is unstable on small samples. Use non-sensitive data only. This is a localhost prototype, not an authenticated production service.

## Screenshot
![LabelLoom dashboard](docs/dashboard.png)

[Mobile dark theme](docs/mobile-dark.png)
