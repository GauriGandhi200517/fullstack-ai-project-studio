# SpacePack

**Personal portfolio prototype – local-only, not deployed.**

Packs bounded rectangular pieces on one sheet with a first-fit shelf algorithm, optional rotation and gap. Shows SVG placement map, occupancy and unplaced pieces.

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
Packed, unplaced, material occupancy and shelf count.

## Limitations
Heuristic, not globally optimal. Ignores grain direction, manufacturing kerf, material properties and safety requirements. No production instructions.

Don't paste private or sensitive information into a public demonstration. Use synthetic or explicitly approved data. The no-storage design is not a security certification.

Dimensions and gaps accept up to three decimal places. Packing uses scaled integer coordinates to prevent floating-point boundary artifacts.
