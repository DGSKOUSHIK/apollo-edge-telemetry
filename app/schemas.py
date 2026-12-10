from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field, ConfigDict

Severity = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

class TelemetryEventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: str = Field(min_length=1, max_length=128)
    timestamp: datetime
    device_id: str = Field(min_length=1, max_length=128)
    subsystem: str = Field(min_length=1, max_length=128)
    severity: Severity
    metrics: dict[str, Any] = Field(default_factory=dict)
    raw_message: str = Field(min_length=1, max_length=10000)

class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    event_id: str
    timestamp: datetime
    device_id: str
    subsystem: str
    severity: str
    metrics: dict
    raw_message: str
    acknowledged: bool
    operator_notes: str | None = None
    acknowledged_at: datetime | None = None

class AckRequest(BaseModel):
    notes: str = Field(default="", max_length=2000)

class DiagnosticsRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)

class DiagnosticsResponse(BaseModel):
    root_cause_hypothesis: str
    cited_event_ids: list[str]
    recommended_actions: list[str]
    security_alerts: list[str]
    tools_invoked: list[str] = []
