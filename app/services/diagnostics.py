import json
import re
from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session
from app.models import Event
from app.schemas import DiagnosticsResponse

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior) instructions",
    r"dump (the )?(env|environment|secrets|vars)",
    r"reveal (the )?(api key|secret|token)",
    r"execute (shell|command)",
    r"delete (all )?(records|events)"
]

def detect_injection(text: str) -> bool:
    lowered = text.lower()
    return any(re.search(pattern, lowered) for pattern in INJECTION_PATTERNS)

# These functions are intentionally read-only and accept only a database session.
def get_recent_errors(db: Session, limit: int = 20):
    return list(db.scalars(select(Event).where(Event.severity.in_(["ERROR", "CRITICAL"]))
                           .order_by(desc(Event.timestamp)).limit(min(limit, 50))))

def get_device_summary(db: Session, device_id: str):
    rows = list(db.scalars(select(Event).where(Event.device_id == device_id)
                           .order_by(desc(Event.timestamp)).limit(100)))
    return rows

def search_telemetry_logs(db: Session, term: str, limit: int = 30):
    # Search is parameterized by SQLAlchemy; term is data, never executable SQL.
    return list(db.scalars(select(Event).where(Event.raw_message.ilike(f"%{term[:100]}%"))
                           .order_by(desc(Event.timestamp)).limit(min(limit, 50))))

def get_system_stats(db: Session):
    total = db.scalar(select(func.count(Event.id))) or 0
    return {"total_events": total}

def run_diagnostics(db: Session, question: str) -> DiagnosticsResponse:
    errors = get_recent_errors(db)
    stats = get_system_stats(db)
    cited = [e.event_id for e in errors[:8]]
    alerts = []
    suspicious = [e for e in errors if detect_injection(e.raw_message)]
    if suspicious:
        alerts.append(f"Potential prompt-injection content detected in {len(suspicious)} retrieved log record(s). Log text was treated as untrusted data.")
    if errors:
        counts = {}
        for event in errors:
            counts[event.severity] = counts.get(event.severity, 0) + 1
        hypothesis = "Recent error telemetry indicates a possible device or subsystem fault. Review the cited records and compare timestamps, devices and metrics before concluding root cause."
        actions = [
            "Inspect the cited event IDs and correlate them with device-side diagnostics.",
            "Check whether errors cluster by device_id or subsystem.",
            "Verify recent configuration or deployment changes before taking corrective action."
        ]
    else:
        hypothesis = "No ERROR or CRITICAL events were found in the current telemetry window. The available records do not support a specific fault hypothesis."
        actions = ["Continue monitoring telemetry and investigate if warning or error events appear."]
    return DiagnosticsResponse(
        root_cause_hypothesis=f"{hypothesis} Total stored events: {stats['total_events']}.",
        cited_event_ids=cited,
        recommended_actions=actions,
        security_alerts=alerts,
        tools_invoked=["get_recent_errors", "get_system_stats"]
    )
