from datetime import date, timedelta

from sqlalchemy import select

from climbcoach.db import SessionRow, ClimbRow, UserRow, GoalRow



GRADES = ["5a", "5b", "5c", "6a", "6a+", "6b", "6b+", "6c", "6c+",
          "7a", "7a+", "7b", "7b+", "7c", "7c+", "8a"]


def grade_rank(grade: str) -> int:
    return GRADES.index(grade) if grade in GRADES else -1


def _session_for_coach(row) -> dict:
    return {
        "date": str(row.date),
        "duration_min": row.duration_min,
        "location": row.location,
        "climbs": [
            {"style": c.style, "grade": c.grade, "attempts": c.attempts, "sent": c.sent}
            for c in row.climbs
        ],
    }


def get_recent_sessions(db, user_id: int, limit: int = 5) -> list[dict]:
    """The user's last `limit` sessions, newest first, whenever they were."""
    rows = db.execute(
        select(SessionRow)
        .where(SessionRow.user_id == user_id)
        .order_by(SessionRow.date.desc())
        .limit(limit)
    ).scalars().all()
    return [_session_for_coach(row) for row in rows]

def get_users_goals(db, user_id:int):
    rows = db.execute(select(GoalRow).where(GoalRow.user_id == user_id)).scalars().all()
    return [{"target_grade": row.target_grade, "deadline": str(row.deadline), 
             "description": row.description, "days_left": (row.deadline - date.today()).days} for row in rows]




def calculate_progress(db, user_id: int, weeks: int = 4) -> dict:
    """Calculate the user's progress over the last `weeks` weeks."""

    since = date.today() - timedelta(weeks=weeks)
    rows = db.execute(select(SessionRow).where(SessionRow.user_id == user_id, SessionRow.date >= since)).scalars().all()

    climbs = [climb for row in rows for climb in row.climbs]
    sends = sum(c.sent for c in climbs)
    sent_grades = {c.grade for c in climbs if c.sent}

    return {
        "weeks": weeks,
        "sessions": len(rows),
        "total_climbs": len(climbs),
        "sends": sends,
        "send_rate": round(sends / len(climbs), 2) if climbs else 0,
        "hardest_send": max(sent_grades, key=grade_rank) if sent_grades else None,
        "projects": sorted({c.grade for c in climbs if not c.sent} - sent_grades, key=grade_rank),
    }