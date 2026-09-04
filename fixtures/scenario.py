from datetime import date, timedelta
from decimal import Decimal

from finops.domain import Usage


def demo_events() -> list[Usage]:
    events = []
    daily_activity = (76, 91, 84, 108, 93, 69, 67, 108, 118, 104, 129, 116, 79, 92)
    departments = (
        ("Customer Support", "Atlas Small", 1_600_000, 34, 9_000),
        ("Engineering", "Atlas Pro", 1_200_000, 48, 7_200),
        ("Operations", "Atlas Small", 900_000, 26, 6_600),
    )
    for index, activity in enumerate(daily_activity):
        day = date(2026, 11, 9) + timedelta(days=index)
        for department, model, tokens, platform_usd, baseline in departments:
            key = f"{department.lower().replace(' ', '-')}-{day}"
            events.append(
                Usage(
                    source="demo-telemetry",
                    event_id=key,
                    day=day,
                    department=department,
                    category="inference",
                    request_id=f"batch-{key}",
                    model=model,
                    input_tokens=tokens * activity // 100,
                    output_tokens=tokens * activity // 400,
                    baseline_seconds=baseline * activity // 100,
                    observed_seconds=baseline * activity // 350,
                )
            )
            events.append(
                Usage(
                    source="demo-billing",
                    event_id=key,
                    day=day,
                    department=department,
                    category="platform",
                    billed_usd=Decimal(platform_usd * activity) / 100,
                )
            )
    return [*events, events[0]]
