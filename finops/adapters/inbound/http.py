from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Annotated

from fastapi import Body, FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.staticfiles import StaticFiles

from finops.adapters.inbound.events import UsageInput
from finops.application import EventConflict, FinOps


def wire_http(finops: FinOps, web_root: Path) -> FastAPI:
    app = FastAPI(title="Department AI FinOps", version="1.0.0")

    @app.get("/api/catalog")
    def catalog():
        return jsonable_encoder(
            {
                "labor_rates": finops.labor_rates,
                "rates": finops.rates,
                "currency": "USD",
            },
            custom_encoder={Decimal: str},
        )

    @app.post("/api/usage")
    def ingest(events: Annotated[list[UsageInput], Body(min_length=1)]):
        try:
            return finops.ingest([event.to_usage() for event in events])
        except EventConflict as error:
            raise HTTPException(409, str(error)) from error
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    @app.get("/api/report")
    def report(
        start: date | None = None,
        end: date | None = None,
        department: str | None = None,
    ):
        try:
            return jsonable_encoder(
                finops.report(start, end, department), custom_encoder={Decimal: str}
            )
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    if (web_root / "index.html").is_file():
        app.mount("/", StaticFiles(directory=web_root, html=True), name="dashboard")
    return app
