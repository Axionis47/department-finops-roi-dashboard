from datetime import date
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from finops.domain import Usage


Identifier = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Count = Annotated[int, Field(strict=True, ge=0, le=2**63 - 1)]
Money = Annotated[Decimal, Field(max_digits=22, decimal_places=12, allow_inf_nan=False)]


class UsageInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: Identifier
    event_id: Identifier
    day: date
    department: Identifier
    category: Literal["inference", "platform", "billing"]
    request_id: Identifier | None = None
    model: Identifier | None = None
    input_tokens: Count = 0
    output_tokens: Count = 0
    billed_usd: Money | None = None
    baseline_seconds: Count | None = None
    observed_seconds: Count | None = None

    @model_validator(mode="after")
    def validate_usage(self) -> Self:
        timing = (self.baseline_seconds, self.observed_seconds)
        if (timing[0] is None) != (timing[1] is None):
            raise ValueError("Supply both baseline and observed time")
        if self.category == "inference" and (
            self.request_id is None or self.model is None
        ):
            raise ValueError("Inference requires a request ID and model")
        if self.category != "inference" and timing[0] is not None:
            raise ValueError("Timing belongs to an inference event")
        if self.category != "inference" and self.billed_usd is None:
            raise ValueError("Platform and billing events require billed USD")
        return self

    def to_usage(self) -> Usage:
        return Usage(**self.model_dump())
