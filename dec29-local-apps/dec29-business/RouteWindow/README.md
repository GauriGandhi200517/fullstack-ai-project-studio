# RouteWindow

Personal portfolio prototype built with AI assistance. A local, self-contained Python/JavaScript application. Not a paid service, deployed product or client project.

Plan a synthetic visit day around availability windows, travel time and service duration.

## Run
Python 3.10+ (standard library only). From this directory: `python server.py --port 8000` then open `http://127.0.0.1:8000/`.

Edit the synthetic example rows, add/remove rows, change settings and calculate. The backend returns metrics, a chart dataset and records. Use the Light/Dark button for a second theme; export results as JSON.

## Calculation and limitations
Euclidean distance with ceil-rounded travel minutes, greedy selection of the nearest feasible visit, earliest window waiting, and optional depot return. Times are minutes since midnight (540 = 09:00); synthetic coordinate grid only. All outputs are deterministic, not AI model predictions. No real vendor data, payment, personal or location tracking. Stateless local loopback service; for public hosting use a production server, HTTPS, rate limits, and appropriate authentication.

## Validation and testing
Content type/length limits, exact static path allow-list, numeric/date/range validation, no external scripts or network services, text-only DOM rendering and restrictive CSP. Run `python -m unittest -v`. Tests include sample and edge cases, invalid input and actual HTTP request flow.
