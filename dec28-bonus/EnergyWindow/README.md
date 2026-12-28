# EnergyWindow

**Personal portfolio prototype – local-only, not deployed.**

Compares time-of-use energy cost with a synthetic rescheduling scenario while conserving total kWh. Rates and loads are illustrative and no device or utility data is accessed.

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
Total usage, baseline cost, shifted cost and difference.

## Limitations
Linear energy rates only; excludes taxes, demand charges, physical constraints and device behavior. No savings guarantees or electrical advice.

Don't paste private or sensitive information into a public demonstration. Use synthetic or explicitly approved data. The no-storage design is not a security certification.

Rates and consumption accept up to four decimal places; decimal arithmetic avoids binary rounding. Costs are reported to four decimal places.
