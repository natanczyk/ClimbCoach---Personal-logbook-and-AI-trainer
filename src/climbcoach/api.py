
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
import anthropic
from climbcoach.db import ClimbRow, GoalRow, SessionRow, UserRow, get_db
from climbcoach.exceptions import ClimbCoachError
from climbcoach.models import Climb, ClimbingSession, User
from climbcoach.coach import CoachAdvice, run_coach
from pwdlib import PasswordHash
import os
from pathlib import Path
import datetime
import jwt
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer

SECRET_KEY = os.environ["SECRET_KEY"]   
ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def create_access_token(user_id: int) -> str:
    expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=60)
    return jwt.encode({"sub": str(user_id), "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)

password_hash = PasswordHash.recommended()


app = FastAPI()


@app.exception_handler(ClimbCoachError)
def climb_coach_exception_handler(request: Request, exc: ClimbCoachError):
    return JSONResponse(
        status_code=422,
        content={"error": type(exc).__name__, "detail": str(exc)},
    )


# --- Pydantic: what the JSON looks like ---

class UserCreate(BaseModel):
    email: str
    password: str

class SessionCreate(BaseModel):
    date: datetime.date | None = None
    duration_min: int | None = None
    location: str | None = None


class ClimbCreate(BaseModel):
    style: str
    grade: str
    attempts: int
    sent: bool
    
class CoachRequest(BaseModel):
    user_input: str


class GoalCreate(BaseModel):
    target_grade: str
    deadline: datetime.date
    description: str | None = None


# --- helpers ---

def get_session_or_404(db: Session, session_id: int, user_id: int) -> SessionRow:
    row = db.execute(select(SessionRow).where(SessionRow.id == session_id, SessionRow.user_id == user_id)).scalar_one_or_none()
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
    
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> UserRow:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = int(payload.get("sub"))
    except (jwt.PyJWTError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid token")    
    user_row = db.execute(select(UserRow).where(UserRow.id == user_id)).scalar_one_or_none()
    if user_row is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user_row


# --- endpoints ---

STATIC_DIR = Path(__file__).parent / "static"


@app.get("/", include_in_schema=False)
def frontend():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def check_health():
    return {"status": "ok"}


@app.get("/sessions")
def get_all_sessions(db: Session = Depends(get_db), current_user: UserRow = Depends(get_current_user)):
    rows = db.execute(select(SessionRow).where(SessionRow.user_id == current_user.id)).scalars().all()
    return [session_to_dict(row) for row in rows]


@app.get("/sessions/{session_id}")
def get_session(session_id: int, db: Session = Depends(get_db), current_user: UserRow = Depends(get_current_user)):
    row = get_session_or_404(db, session_id, current_user.id)
    return session_to_dict(row)



@app.post("/sessions", status_code=201)
def add_session(data: SessionCreate, db: Session = Depends(get_db), current_user: UserRow = Depends(get_current_user)):
    session = ClimbingSession(                 
        date=data.date,
        duration_min=data.duration_min,
        location=data.location,
    )
    row = SessionRow(                          
        date=session.date,
        duration_min=session.duration_min,
        location=session.location,
        user_id=current_user.id
    )
    db.add(row)
    db.commit()                                
    db.refresh(row)                            
    return session_to_dict(row)


@app.delete("/sessions/{session_id}")
def delete_session(session_id: int, db: Session = Depends(get_db), current_user: UserRow = Depends(get_current_user)):
    row = get_session_or_404(db, session_id, current_user.id)
    db.delete(row)
    db.commit()                                
    return {"message": "Session deleted"}


@app.post("/sessions/{session_id}/climbs", status_code=201)
def add_climb_to_session(session_id: int, data: ClimbCreate, db: Session = Depends(get_db), current_user: UserRow = Depends(get_current_user)):
    row = get_session_or_404(db, session_id, current_user.id)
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




@app.post("/coach", response_model=CoachAdvice)
def coach_endpoint(data: CoachRequest, db: Session = Depends(get_db), current_user: UserRow = Depends(get_current_user)):
    try:
        return run_coach(db, user_id=current_user.id, user_input=data.user_input)
    except anthropic.APIError:
        raise HTTPException(status_code=502, detail="Error communicating with the AI service")





# --- goals ---

def goal_to_dict(row: GoalRow) -> dict:
    return {
        "id": row.id,
        "target_grade": row.target_grade,
        "deadline": row.deadline,
        "description": row.description,
        "days_left": (row.deadline - datetime.date.today()).days,
    }


@app.get("/goals")
def get_goals(db: Session = Depends(get_db), current_user: UserRow = Depends(get_current_user)):
    rows = db.execute(select(GoalRow).where(GoalRow.user_id == current_user.id).order_by(GoalRow.deadline)).scalars().all()
    return [goal_to_dict(row) for row in rows]


@app.post("/goals", status_code=201)
def add_goal(data: GoalCreate, db: Session = Depends(get_db), current_user: UserRow = Depends(get_current_user)):
    if data.deadline < datetime.date.today():
        raise HTTPException(status_code=422, detail="Deadline cannot be in the past")
    row = GoalRow(
        user_id=current_user.id,
        target_grade=data.target_grade,
        deadline=data.deadline,
        description=data.description,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return goal_to_dict(row)


@app.delete("/goals/{goal_id}")
def delete_goal(goal_id: int, db: Session = Depends(get_db), current_user: UserRow = Depends(get_current_user)):
    row = db.execute(select(GoalRow).where(GoalRow.id == goal_id, GoalRow.user_id == current_user.id)).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Goal not found")
    db.delete(row)
    db.commit()
    return {"message": "Goal deleted"}



# AUTHENTICATION endpoint

@app.post("/register", status_code=201)
def create_user(data: UserCreate, db: Session = Depends(get_db)):
    rows = db.execute(select(UserRow).where(UserRow.email == data.email)).scalars().all()
    if rows:
        raise HTTPException(status_code=409, detail="Email already registered")
    hashed_password = password_hash.hash(data.password)
    user = UserRow(
        email=data.email,
        password_hash=hashed_password,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "email": user.email}


@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user_row = db.execute(select(UserRow).where(UserRow.email == form_data.username)).scalar_one_or_none()
    if user_row is None or not password_hash.verify(form_data.password, user_row.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    access_token= create_access_token(user_row.id)
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me")
def read_users_me(current_user: UserRow = Depends(get_current_user)):
    return {"id": current_user.id, "email": current_user.email}