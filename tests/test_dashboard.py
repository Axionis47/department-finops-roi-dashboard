from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient

from finops.adapters.inbound.focus import import_focus
from finops.adapters.inbound.http import wire_http
from finops.bootstrap import create_finops
from fixtures.scenario import demo_events


def test_attribution_and_effective_dates(tmp_path):
    service = create_finops(tmp_path / "ledger.sqlite")
    result = service.ingest(demo_events())
    assert (result.inserted, result.duplicates) == (84, 1)
    replay = service.ingest(demo_events())
    assert (replay.inserted, replay.duplicates) == (0, 85)

    client = TestClient(wire_http(service, tmp_path))
    filters = {
        "department": "Customer Support",
        "start": "2026-11-16",
        "end": "2026-11-16",
    }
    report = client.get("/api/report", params=filters).json()
    totals = report["totals"]
    assert totals["billed_usd"] == "36.72"
    assert totals["rated_usd"] == "5.184"
    assert totals["spend_usd"] == "41.904"
    assert totals["seconds_saved"] == 6943
    assert totals["baseline_seconds"] == 9720
    assert totals["observed_seconds"] == 2777
    assert totals["timed_workflows"] == 1
    assert round(Decimal(totals["roi_percent"]), 2) == Decimal("93.30")
    assert [item["department"] for item in report["departments"]] == [
        "Customer Support"
    ]
    assert (
        client.get(
            "/api/report", params={"start": "2026-11-15", "end": "2026-11-10"}
        ).status_code
        == 422
    )
    earlier = client.get(
        "/api/report", params={**filters, "start": "2026-11-15", "end": "2026-11-15"}
    )
    assert earlier.json()["totals"]["rated_usd"] == "4.288"


def test_http_ingestion_and_atomic_conflict(tmp_path):
    service = create_finops(tmp_path / "ledger.sqlite")
    client = TestClient(wire_http(service, tmp_path))
    event = {
        "source": "provider",
        "event_id": "invoice-line-1",
        "day": "2026-11-12",
        "department": "Engineering",
        "category": "inference",
        "model": "Atlas Pro",
        "request_id": "workflow-1",
        "input_tokens": 2_000_000,
        "billed_usd": "5.00",
    }
    assert client.post("/api/usage", json=[event, event]).json() == {
        "inserted": 1,
        "duplicates": 1,
    }
    batch = [{**event, "event_id": "different"}, {**event, "billed_usd": "90"}]
    assert client.post("/api/usage", json=batch).status_code == 409
    totals = client.get("/api/report").json()["totals"]
    assert Decimal(totals["spend_usd"]) == Decimal("5.00")
    assert totals["rated_usd"] == "0"
    assert totals["roi_percent"] is None
    assert (
        client.post(
            "/api/usage", json=[{**event, "billed_usd": None, "model": "Unpriced"}]
        ).status_code
        == 422
    )


def test_focus_billing_import_and_refunds(tmp_path):
    csv = tmp_path / "sample.csv"
    csv.write_text(
        "Id,ProviderName,ChargePeriodStart,BillingCurrency,BilledCost\n"
        "line-1,Example Cloud,2026-11-10 06:00:00,USD,7.12345678901\n"
        "credit-1,Example Cloud,2026-11-10T23:00:00-04:00,USD,-2.12345678901\n"
    )
    service = create_finops(tmp_path / "ledger.sqlite")
    events = import_focus(csv, "Operations", "Id")
    assert service.ingest(events).inserted == 2
    assert service.ingest(events).duplicates == 2
    assert service.report().totals.spend_usd == Decimal(5)
    assert service.report().totals.roi_percent is None
    assert service.report(start=date(2026, 11, 11)).totals.billed_usd == Decimal(
        "-2.12345678901"
    )


def test_counts_workflow_timing_once_across_distinct_cost_events(tmp_path):
    client = TestClient(wire_http(create_finops(tmp_path / "ledger.sqlite"), tmp_path))
    event = {
        "source": "trace",
        "event_id": "step-1",
        "day": "2026-11-12",
        "department": "Engineering",
        "category": "inference",
        "model": "Atlas Pro",
        "request_id": "workflow-1",
        "billed_usd": "2",
        "baseline_seconds": 120,
        "observed_seconds": 60,
    }
    result = client.post("/api/usage", json=[event, {**event, "event_id": "step-2"}])
    assert result.json() == {"inserted": 2, "duplicates": 0}

    totals = client.get("/api/report").json()["totals"]
    assert Decimal(totals["spend_usd"]) == Decimal("4")
    assert totals["timed_workflows"] == 1
    assert totals["seconds_saved"] == 60
    assert totals["baseline_seconds"] == 120
    assert totals["observed_seconds"] == 60
    assert (
        client.post(
            "/api/usage", json=[{**event, "event_id": "step-3", "observed_seconds": 30}]
        ).status_code
        == 409
    )
