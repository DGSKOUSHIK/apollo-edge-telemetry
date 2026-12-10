from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import DiagnosticsRequest, DiagnosticsResponse
from app.services.diagnostics import run_diagnostics

router = APIRouter(prefix="/api/v1/diagnostics", tags=["diagnostics"])

@router.post("/query", response_model=DiagnosticsResponse)
def diagnostics(payload: DiagnosticsRequest, db: Session = Depends(get_db)):
    # Deterministic, read-only baseline. An LLM adapter can be added without expanding tool permissions.
    return run_diagnostics(db, payload.question)
