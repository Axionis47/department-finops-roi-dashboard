from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Protocol

from finops.domain import Entry, Rate, Totals, Usage, attribute_usage, total


class EventConflict(Exception):
    """A source reused an existing event ID with different content."""


@dataclass(frozen=True)
class IngestionResult:
    inserted: int
    duplicates: int


class UsageLedger(Protocol):
    def save(self, entries: list[Entry]) -> IngestionResult: ...

    def find(
        self, start: date | None, end: date | None, department: str | None
    ) -> list[Entry]: ...


@dataclass(frozen=True)
class DailyTotals:
    day: date
    totals: Totals


@dataclass(frozen=True)
class DepartmentTotals:
    department: str
    totals: Totals


@dataclass(frozen=True)
class Report:
    start: date | None
    end: date | None
    totals: Totals
    days: list[DailyTotals]
    departments: list[DepartmentTotals]


@dataclass(frozen=True)
class FinOps:
    ledger: UsageLedger
    rates: tuple[Rate, ...]
    labor_rates: dict[str, Decimal]

    def ingest(self, events: list[Usage]) -> IngestionResult:
        entries = []
        for event in events:
            if event.department not in self.labor_rates:
                raise ValueError(f"Unknown department {event.department!r}")
            entries.append(
                attribute_usage(event, self.rates, self.labor_rates[event.department])
            )
        return self.ledger.save(entries)

    def report(
        self,
        start: date | None = None,
        end: date | None = None,
        department: str | None = None,
    ) -> Report:
        if start is not None and end is not None and start > end:
            raise ValueError("Start date must be on or before end date")
        if department is not None and department not in self.labor_rates:
            raise ValueError(f"Unknown department {department!r}")

        entries = self.ledger.find(start, end, department)
        daily: dict[date, list[Entry]] = defaultdict(list)
        departments: dict[str, list[Entry]] = defaultdict(list)
        for entry in entries:
            daily[entry.usage.day].append(entry)
            departments[entry.usage.department].append(entry)
        days = sorted(daily)
        return Report(
            start=start or (days[0] if days else None),
            end=end or (days[-1] if days else None),
            totals=total(entries),
            days=[DailyTotals(day, total(daily[day])) for day in days],
            departments=[
                DepartmentTotals(name, total(departments[name]))
                for name in sorted(departments)
            ],
        )
