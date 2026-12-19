"""Strict request models for the lab and admin endpoints (D034). Unknown fields are refused, and rejected input is
never echoed back (so a mistyped password cannot appear in an error)."""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ..api.schemas import Variant
from ..panels import PANELS

SAMPLE_ID = re.compile(r"[A-Za-z0-9_-]{1,40}")
PATIENT_ID = re.compile(r"[A-Za-z0-9_.-]{1,64}")
USERNAME = re.compile(r"[A-Za-z0-9_.-]{3,32}")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]+")
Role = Literal["technician", "reviewer", "admin"]
Call = Literal["R", "S", "U"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True, str_max_length=2000)


class LoginRequest(Strict):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class LabSample(Strict):
    sample_id: str
    patient_id: str | None = None
    assay: str = "wgs"
    variants: list[Variant] = Field(default_factory=list, max_length=500)

    @field_validator("sample_id")
    @classmethod
    def _sample_id(cls, value: str) -> str:
        if not SAMPLE_ID.fullmatch(value):
            raise ValueError("sample_id must match ^[A-Za-z0-9_-]{1,40}$")
        return value

    @field_validator("patient_id")
    @classmethod
    def _patient_id(cls, value: str | None) -> str | None:
        if value is not None and (not PATIENT_ID.fullmatch(value) or value in {".", ".."}):
            raise ValueError("patient_id must use letters, digits, dot, dash or underscore (1 to 64)")
        return value

    @field_validator("assay")
    @classmethod
    def _assay(cls, value: str) -> str:
        if value not in PANELS:
            raise ValueError("Use a supported sequencing assay.")
        return value


class LabSamplesRequest(Strict):
    prevalence: float | None = Field(None, ge=0.001, le=0.5)
    samples: list[LabSample] = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def _unique(self) -> LabSamplesRequest:
        ids = [s.sample_id for s in self.samples]
        if len(ids) != len(set(ids)):
            raise ValueError("sample_id values must be unique in one request")
        return self


class ReviewRequest(Strict):
    decision: Literal["accept", "override"]
    final_call: Call | None = None
    reason: str

    @field_validator("reason")
    @classmethod
    def _reason(cls, value: str) -> str:
        cleaned = _CONTROL.sub(" ", value).strip()
        if not 5 <= len(cleaned) <= 500:
            raise ValueError("Give a reason of 5 to 500 characters.")
        return cleaned

    @model_validator(mode="after")
    def _needs_call(self) -> ReviewRequest:
        if self.decision == "override" and self.final_call is None:
            raise ValueError("An override needs the final call (R, S or U).")
        return self


class UserCreate(Strict):
    username: str
    password: str = Field(min_length=1, max_length=128)
    role: Role

    @field_validator("username")
    @classmethod
    def _username(cls, value: str) -> str:
        if not USERNAME.fullmatch(value):
            raise ValueError("username must be 3 to 32 letters, digits, dot, dash or underscore")
        return value


class UserUpdate(Strict):
    role: Role | None = None
    active: bool | None = None
    password: str | None = Field(None, min_length=1, max_length=128)

    @model_validator(mode="after")
    def _something(self) -> UserUpdate:
        if self.role is None and self.active is None and self.password is None:
            raise ValueError("Change at least one of role, active or password.")
        return self
