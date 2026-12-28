# ReadabilityForge

**Personal portfolio prototype – local-only, not deployed.**

Provides heuristic Flesch Reading Ease, grade estimate, long-sentence flags, paragraph and word counts, and common content terms for English prose.

## Run
Python 3.10+ (no installation or dependencies):
```sh
python app.py --port 8000
```
Open http://127.0.0.1:8000 and edit the synthetic inputs, compare outputs or export the real result as JSON.

## Test
```sh
python -m unittest -v
```

## Architecture and deployment
The vanilla HTML/CSS/JS frontend sends bounded input to Python's WSGI `application` function via JSON. All processing uses standard-library algorithms, no accounts, filesystem storage or third-party APIs. The included development server binds only to loopback. For deployment use a reviewed HTTPS WSGI host, configure APP_ALLOWED_HOSTS to the exact host, add production request timeouts and rate limits, and retest on the actual host. No public deployment has occurred.

## Capabilities
Word count, average sentence length, reading ease and long sentences.

## Limitations
Approximate English syllable/sentence heuristics, not an assessment of intelligence or accessibility compliance. Abbreviations, names and other languages can skew scores.

Don't paste private or sensitive information into a public demonstration. Use synthetic or explicitly approved data. The no-storage design is not a security certification.
