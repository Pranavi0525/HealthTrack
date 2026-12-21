"""Request/response models. All input validation lives here."""
from datetime import datetime, timedelta, timezone
from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator
from pydantic.types import StringConstraints

# Letters, digits, underscore, dash. Keeps IDs URL-safe and boring.
PatientId = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64,
                           pattern=r"^[A-Za-z0-9_-]+$")
]

CLOCK_SKEW = timedelta(minutes=5)  # tolerate small browser/server clock drift


class SymptomCreate(BaseModel):
    patient_id: PatientId
    description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    # StrictInt: rejects "7", 7.5 and true instead of silently coercing them.
    severity: StrictInt = Field(ge=1, le=10)
    # Optional so patients can back-date an entry ("I had a headache yesterday").
    timestamp: Optional[datetime] = None

    @field_validator("timestamp")
    @classmethod
    def normalise_timestamp(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is None:
            return None
        if value.tzinfo is None:  # treat naive times as UTC
            value = value.replace(tzinfo=timezone.utc)
        value = value.astimezone(timezone.utc)
        if value > datetime.now(timezone.utc) + CLOCK_SKEW:
            raise ValueError("timestamp cannot be in the future")
        return value


class SymptomUpdate(BaseModel):
    """Partial edit: only the fields sent are changed."""
    model_config = ConfigDict(extra="forbid")

    description: Optional[Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]] = None
    severity: Optional[StrictInt] = Field(default=None, ge=1, le=10)

    @model_validator(mode="after")
    def require_a_change(self):
        if self.description is None and self.severity is None:
            raise ValueError("send a description or a severity")
        return self


class SymptomOut(BaseModel):
    id: int
    patient_id: str
    description: str
    severity: int
    timestamp: str  # ISO-8601 UTC, e.g. 2026-12-21T09:42:00.000Z
