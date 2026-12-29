# RenewalCanvas

Personal portfolio prototype built with AI assistance. A local, self-contained Python/JavaScript application. Not a paid service, deployed product or client project.

Map predictable recurring charges to notice deadlines and a future expense calendar.

## Run
Python 3.10+ (standard library only). From this directory: `python server.py --port 8000` then open `http://127.0.0.1:8000/`.

Edit the synthetic example rows, add/remove rows, change settings and calculate. The backend returns metrics, a chart dataset and records. Use the Light/Dark button for a second theme; export results as JSON.

## Calculation and limitations
Monthly, quarterly and annual recurrences anchored to the original day with end-of-month clamping; notice deadlines subtract calendar days. Horizon includes its end date. No vendor contact or cancellation. All outputs are deterministic, not AI model predictions. No real vendor data, payment, personal or location tracking. Stateless local loopback service; for public hosting use a production server, HTTPS, rate limits, and appropriate authentication.

## Validation and testing
Content type/length limits, exact static path allow-list, numeric/date/range validation, no external scripts or network services, text-only DOM rendering and restrictive CSP. Run `python -m unittest -v`. Tests include sample and edge cases, invalid input and actual HTTP request flow.
