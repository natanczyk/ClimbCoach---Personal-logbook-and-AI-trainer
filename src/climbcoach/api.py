import datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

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


# --- in-memory "database" ---

sessions: dict[int, ClimbingSession] = {}
next_session_id = 1


# --- helpers ---

def get_session_or_404(session_id: int) -> ClimbingSession:
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    return sessions[session_id]


def session_to_dict(session_id: int, session: ClimbingSession) -> dict:
    return {
        "id": session_id,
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
def get_all_sessions():
    return [session_to_dict(sid, s) for sid, s in sessions.items()]


@app.get("/sessions/{session_id}")
def get_session(session_id: int):
    session = get_session_or_404(session_id)
    return session_to_dict(session_id, session)


@app.post("/sessions", status_code=201)
def add_session(data: SessionCreate):
    global next_session_id
    session = ClimbingSession(
        date=data.date,
        duration_min=data.duration_min,
        location=data.location,
    )
    new_id = next_session_id
    next_session_id += 1
    sessions[new_id] = session
    return session_to_dict(new_id, session)


@app.delete("/sessions/{session_id}")
def delete_session(session_id: int):
    get_session_or_404(session_id)
    del sessions[session_id]
    return {"message": "Session deleted"}


@app.post("/sessions/{session_id}/climbs", status_code=201)
def add_climb_to_session(session_id: int, data: ClimbCreate):
    session = get_session_or_404(session_id)
    climb = Climb(
        style=data.style,
        grade=data.grade,
        attempts=data.attempts,
        sent=data.sent,
    )
    session.add_climb(climb)
    return session_to_dict(session_id, session)