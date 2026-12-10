import json
from datetime import datetime, timezone
from pathlib import Path
from pydantic import ValidationError
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session
from app.models import Event
from app.schemas import TelemetryEventIn

def persist_event(db: Session, payload: dict) -> bool:
    event = TelemetryEventIn.model_validate(payload)
    values = event.model_dump()
    stmt = insert(Event).values(**values).on_conflict_do_nothing(index_elements=["event_id"])
    result = db.execute(stmt)
    db.commit()
    return result.rowcount == 1

def write_dead_letter(path: Path, raw_line: str, reason: str, source: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "rejected_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "reason": reason,
        "raw_line": raw_line.rstrip("\n")
    }
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
