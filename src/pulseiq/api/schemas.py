"""Request and response contracts. These are the public API surface; change them deliberately."""
from __future__ import annotations

import re
from typing import Optional

from pydantic import BaseModel, Field, field_validator

PATIENT_CODE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class PredictRequest(BaseModel):
    patient_code: Optional[str] = Field(
        default=None, description="Opaque hospital reference code. Never a name. Max 64 chars.")
    features: dict[str, float] = Field(..., description="All 30 WDBC measurements, keyed by feature name.")

    @field_validator("patient_code")
    @classmethod
    def _check_code(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        if not PATIENT_CODE_PATTERN.match(v):
            raise ValueError("patient_code may contain only letters, digits, '-' and '_' (max 64)")
        return v


class ContributionItem(BaseModel):
    feature: str
    value: float
    baseline: float
    contribution: float
    direction: str


class Explanation(BaseModel):
    probability: float
    baseline_note: str
    top_features: list[ContributionItem]


class PredictResponse(BaseModel):
    id: int
    patient_code: Optional[str]
    probability: float
    predicted_label: int
    predicted_diagnosis: str
    risk_band: str
    threshold: float
    model_name: str
    model_version: str
    explanation: Optional[Explanation] = None
    created_at: str
