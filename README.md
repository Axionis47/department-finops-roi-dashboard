# Department AI FinOps Dashboard

FinOps and AI platform teams use this dashboard to attribute AI charges to departments and compare spend with the estimated labor value of faster workflows. The demo uses a reproducible ledger across Customer Support, Engineering, and Operations. It shows billed charges and token-rated costs separately, plus measured time differences and modeled return on investment (ROI).

## Why it matters now

The FinOps Foundation's 2026 survey identifies AI cost management as the highest-priority skill for respondents to develop. As spend crosses providers and departments, teams need enough detail to reconcile charges and explain the assumptions behind a value claim. This demo traces one department's figures to synthetic usage and time measurements and checks the billed-cost importer against the Foundation's anonymized FOCUS data. [State of FinOps 2026](https://data.finops.org/)

## Run the demo

From this folder, use Python 3.12 and Node.js 22.12 or later.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
npm ci
npm run build
python -m finops seed
python -m uvicorn finops.bootstrap:create_app --factory --port 8099
```

Open [the dashboard](http://127.0.0.1:8099/). The unfiltered dashboard shows **$1,683.53 attributed spend**, **$3,170.07 modeled labor value**, and **88.3% modeled ROI**. Choose Customer Support and set both dates to November 16, 2026. The report displays **$41.90 spend**, including **$36.72 billed** and **$5.18 rated**, and **93.3% modeled ROI**. Open **Calculation notes** for the labor assumptions and rate history.

```sh
python -m pytest -q
curl -fsS 'http://127.0.0.1:8099/api/report?department=Customer%20Support&start=2026-11-16&end=2026-11-16'
```

For live UI edits, run `npm run dev` in a second terminal while Uvicorn is running. Vite forwards `/api` requests to the same ledger service.

## Follow a charge

1. [`ingest` in the HTTP adapter](finops/adapters/inbound/http.py) accepts a JSON array of normalized events at `POST /api/usage`. Each event carries a source, event ID, usage date, department, and category. Inference records add the request ID, model, input tokens, and output tokens. An optional timing sample carries baseline and observed seconds.
2. [`FinOps.ingest`](finops/application.py) resolves each department's labor rate and calls [`attribute_usage`](finops/domain.py). A supplied billing amount takes precedence over token rating for that event. Otherwise the domain selects the most recent token rate effective on or before the usage date.
3. [`SQLiteLedger.save`](finops/adapters/outbound/sqlite.py) stores the original event and the resolved values together. An exact replay of the same source and event ID is accepted once. A changed payload with the same key returns HTTP 409 and rolls back the batch.
4. [`FinOps.report`](finops/application.py) queries the ledger for the inclusive date range and department, then [`total`](finops/domain.py) calculates aggregate spend, time, and ROI. [`useLedger`](frontend/main.tsx) loads this report when the user changes a filter.

The selected Customer Support example has 1,728,000 input tokens at $1.50 per million and 432,000 output tokens at $6 per million, for exactly $5.184. Its 9,720 baseline seconds minus 2,777 observed seconds yields 6,943 seconds saved. At $42 an hour the modeled labor value is about $81.00. ROI is the modeled labor value minus attributed spend, divided by spend. The UI rounds display values and leaves raw calculation values available through the API. ROI requires positive spend and timing evidence.

Pricing and labor assumptions are versioned in [the demo configuration](fixtures/assumptions.json). Store one timing sample per measured workflow segment. Use stable source IDs for retries. The ingestion adapter accepts normalized events and follows the OpenTelemetry conventions for model and input/output token fields. [OpenTelemetry GenAI attributes](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)

## Import the billing sample

Download the [1,000-row FOCUS sample CSV](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS-Sample-Data/blob/main/FOCUS-1.0/focus_sample.csv) into a directory of your choice. Load it into a separate database so it has its own report window.

```sh
python -m finops --database .data/focus.sqlite import-focus /path/to/focus_sample.csv --department Operations
FINOPS_DB=.data/focus.sqlite python -m uvicorn finops.bootstrap:create_app --factory --port 8099
```

The import expects USD, a provider, a charge-period start, a billed cost, and a stable line identifier. The sample provides an `Id` column. Use `--line-id-column` for a different provider-specific identifier. For this sample all rows are intentionally attributed to Operations. A production source needs the company's allocation rules before import.

## Engineering decisions

Rate individual usage events and count timing once per workflow. One workflow can produce several charges. The ledger accepts the charges and rejects a conflicting observation for the same workflow. A regression test uses two charge events with the same observation and verifies one time saving.

## Adjacent use cases

An operations team could measure AI cost per processed invoice. Reuse usage attribution. Add invoice completion events and measure how long the manual workflow takes.

## Verified locally

- The API tests cover dated model rates, department and date filtering, idempotent replay, conflicting event IDs with transaction rollback, unpriced models, and FOCUS credits.
- The Foundation's actual sample imported all 1,000 rows. The exact billed sum reconciled to **$20.52022672899**, and replay skipped all 1,000 rows.
- Headless Chromium verified department and date filtering, dashboard totals, the calculation notes dialog, filter reset, and the layout at 390 px.
- The browser build uses React and TypeScript. The API uses FastAPI with SQLite to keep the local demo single-process and container-free. A live rollout needs an authenticated ingestion path, company rate cards and labor assumptions, a tenant-aware ledger, and a collector adapter for the company's telemetry format.

## Project record

The local implementation was first verified on November 25, 2026. The initial commit uses September 4, 2026 as a retrospective portfolio date.
