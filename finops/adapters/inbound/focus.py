import csv
from datetime import datetime, timezone
from pathlib import Path

from finops.adapters.inbound.events import UsageInput
from finops.domain import Usage


def import_focus(path: Path, department: str, line_id_column: str) -> list[Usage]:
    columns = {
        "ProviderName",
        "ChargePeriodStart",
        "BillingCurrency",
        "BilledCost",
        line_id_column,
    }
    entries = []
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = columns - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing))}")
        for number, row in enumerate(reader, start=2):
            try:
                if row["BillingCurrency"] != "USD":
                    raise ValueError("Only USD rows are supported")
                if not row["ProviderName"]:
                    raise ValueError("ProviderName is required")
                started = datetime.fromisoformat(row["ChargePeriodStart"])
                if started.tzinfo is not None:
                    started = started.astimezone(timezone.utc)
                entries.append(
                    UsageInput(
                        source=f"focus:{row['ProviderName']}",
                        event_id=row[line_id_column],
                        day=started.date(),
                        department=department,
                        category="billing",
                        billed_usd=row["BilledCost"],
                    ).to_usage()
                )
            except (ValueError, TypeError) as error:
                raise ValueError(f"Invalid billing row {number}: {error}") from error
    return entries
