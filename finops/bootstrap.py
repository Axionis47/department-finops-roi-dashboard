import json
from datetime import date
from decimal import Decimal
from os import environ
from pathlib import Path

from finops.adapters.inbound.http import wire_http
from finops.adapters.outbound.sqlite import SQLiteLedger
from finops.application import FinOps
from finops.domain import Rate


ROOT = Path(__file__).resolve().parent.parent


def create_finops(database: Path | None = None) -> FinOps:
    assumptions = json.loads((ROOT / "fixtures" / "assumptions.json").read_text())
    rates = tuple(
        Rate(
            model=rate["model"],
            effective_on=date.fromisoformat(rate["effective_on"]),
            input_per_million=Decimal(rate["input_per_million"]),
            output_per_million=Decimal(rate["output_per_million"]),
        )
        for rate in assumptions["rates"]
    )
    wages = {name: Decimal(value) for name, value in assumptions["labor_rates"].items()}
    database = database or Path(
        environ.get("FINOPS_DB", ROOT / ".data" / "finops.sqlite3")
    )
    return FinOps(SQLiteLedger(database), rates, wages)


def create_app():
    return wire_http(create_finops(), ROOT / "dist")
