from contextlib import closing
from dataclasses import asdict
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import sqlite3

from finops.application import EventConflict, IngestionResult
from finops.domain import Entry, Usage


def encode_usage(usage: Usage) -> str:
    row = asdict(usage)
    row["day"] = usage.day.isoformat()
    if usage.billed_usd is not None:
        row["billed_usd"] = str(usage.billed_usd.normalize())
    return json.dumps(row, sort_keys=True)


def decode_entry(row: tuple[str, str, int, str]) -> Entry:
    event_json, rated, seconds, labor_value = row
    event = json.loads(event_json)
    event["day"] = date.fromisoformat(event["day"])
    if event["billed_usd"] is not None:
        event["billed_usd"] = Decimal(event["billed_usd"])
    return Entry(Usage(**event), Decimal(rated), seconds, Decimal(labor_value))


class SQLiteLedger:
    def __init__(self, database: Path):
        self.database = database
        database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS usage (
                    source TEXT NOT NULL,
                    event_id TEXT NOT NULL,
                    day TEXT NOT NULL,
                    department TEXT NOT NULL,
                    event_json TEXT NOT NULL,
                    rated_usd TEXT NOT NULL,
                    seconds_saved INTEGER NOT NULL,
                    labor_value_usd TEXT NOT NULL,
                    PRIMARY KEY (source, event_id)
                );
                CREATE INDEX IF NOT EXISTS usage_day_department ON usage(day, department);
            """)

    def save(self, entries: list[Entry]) -> IngestionResult:
        inserted = 0
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            for entry in entries:
                event = entry.usage
                encoded = encode_usage(event)
                key = (event.source, event.event_id)
                row = connection.execute(
                    "SELECT event_json FROM usage WHERE source = ? AND event_id = ?",
                    key,
                ).fetchone()
                if row is not None:
                    if row[0] != encoded:
                        raise EventConflict(
                            f"Conflicting event ID {event.event_id!r} from {event.source!r}"
                        )
                    continue
                if event.baseline_seconds is not None:
                    recorded_timing = connection.execute(
                        """
                        SELECT day, json_extract(event_json, '$.baseline_seconds'),
                               json_extract(event_json, '$.observed_seconds')
                        FROM usage
                        WHERE department = ? AND json_extract(event_json, '$.request_id') = ?
                          AND json_type(event_json, '$.baseline_seconds') = 'integer'
                        ORDER BY day, source, event_id
                        LIMIT 1
                        """,
                        (event.department, event.request_id),
                    ).fetchone()
                    timing = (
                        event.day.isoformat(),
                        event.baseline_seconds,
                        event.observed_seconds,
                    )
                    if recorded_timing is not None and recorded_timing != timing:
                        raise EventConflict(
                            f"Conflicting timing for request {event.request_id!r}"
                        )
                connection.execute(
                    "INSERT INTO usage VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        *key,
                        event.day.isoformat(),
                        event.department,
                        encoded,
                        str(entry.rated_usd),
                        entry.seconds_saved,
                        str(entry.labor_value_usd),
                    ),
                )
                inserted += 1
        return IngestionResult(inserted=inserted, duplicates=len(entries) - inserted)

    def find(
        self, start: date | None, end: date | None, department: str | None
    ) -> list[Entry]:
        clauses: list[str] = []
        values: list[str] = []
        for column, comparator, value in (
            ("day", ">=", start.isoformat() if start is not None else None),
            ("day", "<=", end.isoformat() if end is not None else None),
            ("department", "=", department),
        ):
            if value is not None:
                clauses.append(f"{column} {comparator} ?")
                values.append(value)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with closing(sqlite3.connect(self.database)) as connection:
            rows = connection.execute(
                "SELECT event_json, rated_usd, seconds_saved, labor_value_usd FROM usage"
                + where
                + " ORDER BY day, source, event_id",
                values,
            )
            return [decode_entry(row) for row in rows]
