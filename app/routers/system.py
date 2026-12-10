import json
from pathlib import Path
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.config import DEAD_LETTER_PATH
from app.database import get_db
from app.models import Event

router = APIRouter(tags=["system"])

@router.get("/health")
def health():
    return {"status": "ok", "service": "secure-edge-log-watcher"}

@router.get("/api/v1/stats")
def stats(db: Session = Depends(get_db)):
    total = db.scalar(select(func.count(Event.id))) or 0
    severity_rows = db.execute(select(Event.severity, func.count(Event.id)).group_by(Event.severity)).all()
    acknowledged = db.scalar(select(func.count(Event.id)).where(Event.acknowledged.is_(True))) or 0
    rejected = 0
    if Path(DEAD_LETTER_PATH).exists():
        with Path(DEAD_LETTER_PATH).open(encoding="utf-8") as handle:
            rejected = sum(1 for line in handle if line.strip())
    return {"total_events": total, "severity_breakdown": {k:v for k,v in severity_rows},
            "acknowledged": acknowledged, "unacknowledged": total-acknowledged,
            "dead_letter_rejections": rejected}
