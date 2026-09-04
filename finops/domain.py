from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Rate:
    model: str
    effective_on: date
    input_per_million: Decimal
    output_per_million: Decimal


@dataclass(frozen=True)
class Usage:
    source: str
    event_id: str
    day: date
    department: str
    category: str
    request_id: str | None = None
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    billed_usd: Decimal | None = None
    baseline_seconds: int | None = None
    observed_seconds: int | None = None


@dataclass(frozen=True)
class Entry:
    usage: Usage
    rated_usd: Decimal
    seconds_saved: int
    labor_value_usd: Decimal


@dataclass(frozen=True)
class Totals:
    billed_usd: Decimal
    rated_usd: Decimal
    spend_usd: Decimal
    labor_value_usd: Decimal
    seconds_saved: int
    baseline_seconds: int
    observed_seconds: int
    timed_workflows: int
    input_tokens: int
    output_tokens: int
    requests: int
    roi_percent: Decimal | None


def attribute_usage(
    usage: Usage, rates: tuple[Rate, ...], hourly_rate: Decimal
) -> Entry:
    rated_usd = Decimal(0)
    if usage.billed_usd is None:
        applicable = [
            rate
            for rate in rates
            if rate.model == usage.model and rate.effective_on <= usage.day
        ]
        if not applicable:
            raise ValueError(f"No token rate for {usage.model!r} on {usage.day}")
        rate = max(applicable, key=lambda value: value.effective_on)
        rated_usd = (
            usage.input_tokens * rate.input_per_million
            + usage.output_tokens * rate.output_per_million
        ) / 1_000_000

    seconds_saved = 0
    if usage.baseline_seconds is not None and usage.observed_seconds is not None:
        seconds_saved = usage.baseline_seconds - usage.observed_seconds
    labor_value_usd = Decimal(seconds_saved) * hourly_rate / 3600
    return Entry(usage, rated_usd, seconds_saved, labor_value_usd)


def total(entries: list[Entry]) -> Totals:
    billed = sum(
        (entry.usage.billed_usd or Decimal(0) for entry in entries), Decimal(0)
    )
    rated = sum((entry.rated_usd for entry in entries), Decimal(0))
    spend = billed + rated
    requests = {
        (entry.usage.department, entry.usage.request_id)
        for entry in entries
        if entry.usage.request_id is not None
    }
    timed_workflows: dict[tuple[str, str], Entry] = {}
    for entry in entries:
        usage = entry.usage
        if usage.request_id is not None and usage.baseline_seconds is not None:
            timed_workflows.setdefault((usage.department, usage.request_id), entry)
    timings = timed_workflows.values()
    labor = sum((entry.labor_value_usd for entry in timings), Decimal(0))
    return Totals(
        billed_usd=billed,
        rated_usd=rated,
        spend_usd=spend,
        labor_value_usd=labor,
        seconds_saved=sum(entry.seconds_saved for entry in timings),
        baseline_seconds=sum(entry.usage.baseline_seconds or 0 for entry in timings),
        observed_seconds=sum(entry.usage.observed_seconds or 0 for entry in timings),
        timed_workflows=len(timed_workflows),
        input_tokens=sum(entry.usage.input_tokens for entry in entries),
        output_tokens=sum(entry.usage.output_tokens for entry in entries),
        requests=len(requests),
        roi_percent=(labor - spend) / spend * 100
        if spend > 0 and timed_workflows
        else None,
    )
