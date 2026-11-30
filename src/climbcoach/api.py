import datetime

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from climbcoach.db import ClimbRow, SessionRow, get_db
from climbcoach.exceptions import ClimbCoachError
from climbcoach.models import Climb, ClimbingSession

app = FastAPI()


@app.exception_handler(ClimbCoachError)
def climb_coach_exception_handler(request: Request, exc: ClimbCoachError):
    return JSONResponse(
        status_code=422,
        content={"error": type(exc).__name__, "detail": str(exc)},
    )


# --- Pydantic: what the JSON looks like ---

class SessionCreate(BaseModel):
    date: datetime.date | None = None
    duration_min: int | None = None
    location: str | None = None


class ClimbCreate(BaseModel):
    style: str
    grade: str
    attempts: int
    sent: bool


# --- helpers ---

def get_session_or_404(db: Session, session_id: int) -> SessionRow:
    row = db.execute(select(SessionRow).where(SessionRow.id == session_id)).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return row


def to_domain(row: SessionRow) -> ClimbingSession:
    session = ClimbingSession(
        date=row.date,
        duration_min=row.duration_min,
        location=row.location,
    )
    for c in row.climbs:
        session.add_climb(Climb(style=c.style, grade=c.grade, attempts=c.attempts, sent=c.sent))
    return session


def session_to_dict(row: SessionRow) -> dict:
    session = to_domain(row)
    return {
        "id": row.id,
        "date": session.date,
        "duration_min": session.duration_min,
        "location": session.location,
        "climbs": session.climbs,
        "completed": session.completed_count(),
        "completion_rate": session.completion_rate(),
    }


# --- endpoints ---

@app.get("/health")
def check_health():
    return {"status": "ok"}


@app.get("/sessions")
def get_all_sessions(db: Session = Depends(get_db)):
    rows = db.execute(select(SessionRow)).scalars().all()
    return [session_to_dict(row) for row in rows]


@app.get("/sessions/{session_id}")
def get_session(session_id: int, db: Session = Depends(get_db)):
    row = get_session_or_404(db, session_id)
    return session_to_dict(row)


@app.post("/sessions", status_code=201)
def add_session(data: SessionCreate, db: Session = Depends(get_db)):
    session = ClimbingSession(                 
        date=data.date,
        duration_min=data.duration_min,
        location=data.location,
    )
    row = SessionRow(                          
        date=session.date,
        duration_min=session.duration_min,
        location=session.location,
    )
    db.add(row)
    db.commit()                                
    db.refresh(row)                            
    return session_to_dict(row)


@app.delete("/sessions/{session_id}")
def delete_session(session_id: int, db: Session = Depends(get_db)):
    row = get_session_or_404(db, session_id)
    db.delete(row)
    db.commit()                                
    return {"message": "Session deleted"}


@app.post("/sessions/{session_id}/climbs", status_code=201)
def add_climb_to_session(session_id: int, data: ClimbCreate, db: Session = Depends(get_db)):
    row = get_session_or_404(db, session_id)
    climb = Climb(                             
        style=data.style,
        grade=data.grade,
        attempts=data.attempts,
        sent=data.sent,
    )
    row.climbs.append(ClimbRow(                
        style=data.style,
        grade=climb.grade,
        attempts=climb.attempts,
        sent=climb.sent,
    ))
    db.commit()                                
    db.refresh(row)
    return session_to_dict(row)