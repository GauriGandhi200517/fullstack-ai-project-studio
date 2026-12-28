# ChoiceRunoff

**Personal portfolio prototype – local-only, not deployed.**

Simulates an instant-runoff count over fictional group-choice bundles, including exhausted ballots, strict majority checks, elimination and unresolved ties. Shows tally history and round graphics.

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
Total preferences, active/ exhausted weight, rounds and outcome.

## Limitations
Educational model only, not an official voting system, election advice, persuasion or legal compliance. Lowest-place ties intentionally require a human rule; simulation does not select a winner then.

Don't paste private or sensitive information into a public demonstration. Use synthetic or explicitly approved data. The no-storage design is not a security certification.
