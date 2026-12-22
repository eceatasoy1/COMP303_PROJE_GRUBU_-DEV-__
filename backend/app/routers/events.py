"""/api/health and /api/events."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.db import get_db
from app.models import Event
from app.schemas import Deleted, EventCreate, EventOut
from app.services import storage

router = APIRouter(prefix="/api", tags=["events"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/events", response_model=list[EventOut])
def list_events(db: Session = Depends(get_db)):
    stmt = select(Event).order_by(Event.date.desc().nulls_last(), Event.id.desc())
    return db.scalars(stmt).all()


@router.post("/events", response_model=EventOut, status_code=201, dependencies=[Depends(require_admin)])
def create_event(body: EventCreate, db: Session = Depends(get_db)):
    ev = Event(**body.model_dump())
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


def get_event_or_404(db: Session, event_id: int) -> Event:
    ev = db.get(Event, event_id)
    if ev is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return ev


@router.delete("/events/{event_id}", response_model=Deleted, dependencies=[Depends(require_admin)])
def delete_event(event_id: int, db: Session = Depends(get_db)):
    db.delete(get_event_or_404(db, event_id))
    db.commit()
    storage.delete_event_files(event_id)
    return Deleted()
