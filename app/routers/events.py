from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Event
from app.schemas import TelemetryEventIn, EventOut, AckRequest
from app.services.ingestion import persist_event

router = APIRouter(prefix="/api/v1/events", tags=["events"])

@router.post("")
def ingest_events(payload: TelemetryEventIn | list[TelemetryEventIn], db: Session = Depends(get_db)):
    items = payload if isinstance(payload, list) else [payload]
    inserted = 0
    for item in items:
        inserted += int(persist_event(db, item.model_dump()))
    return {"received": len(items), "inserted": inserted, "duplicates": len(items) - inserted}

@router.get("", response_model=list[EventOut])
def list_events(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
                device_id: str | None = None, severity: str | None = None,
                acknowledged: bool | None = None, db: Session = Depends(get_db)):
    stmt = select(Event)
    if device_id: stmt = stmt.where(Event.device_id == device_id)
    if severity: stmt = stmt.where(Event.severity == severity.upper())
    if acknowledged is not None: stmt = stmt.where(Event.acknowledged == acknowledged)
    return list(db.scalars(stmt.order_by(desc(Event.timestamp)).limit(limit).offset(offset)))

@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: str, db: Session = Depends(get_db)):
    event = db.scalar(select(Event).where(Event.event_id == event_id))
    if not event: raise HTTPException(404, "Event not found")
    return event

@router.patch("/{event_id}/ack", response_model=EventOut)
def acknowledge(event_id: str, payload: AckRequest, db: Session = Depends(get_db)):
    event = db.scalar(select(Event).where(Event.event_id == event_id))
    if not event: raise HTTPException(404, "Event not found")
    event.acknowledged = True
    event.operator_notes = payload.notes
    event.acknowledged_at = datetime.now(timezone.utc)
    db.commit(); db.refresh(event)
    return event

@router.delete("/{event_id}")
def delete_event(event_id: str, db: Session = Depends(get_db)):
    event = db.scalar(select(Event).where(Event.event_id == event_id))
    if not event: raise HTTPException(404, "Event not found")
    db.delete(event); db.commit()
    return {"deleted": event_id}
