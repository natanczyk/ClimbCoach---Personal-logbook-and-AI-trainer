from climbcoach.models import ClimbingSession, Climb, InvalidClimbError, Style, InvalidSessionError
import datetime
import pytest

def test_completion_rate_six_of_eight():
    session = ClimbingSession(duration_min=90, location="Murall")
    for _ in range(6):
        session.add_climb(Climb(style=Style.LEAD, grade="6a", attempts=1, sent=True))
    for _ in range(2):
        session.add_climb(Climb(style=Style.LEAD, grade="6b", attempts=1, sent=False))
    result = session.completion_rate()

    
    assert result == 0.75
    
def test_flash():
    climb= Climb(style="Lead",
                grade="8b",
                attempts=3,
                sent=True
                )
    assert climb.is_flash()==False
    
def test_exception_invalid_style():
    with pytest.raises(InvalidClimbError):
        climb= Climb(style="invalid_style",
                grade="8b",
                attempts=3,
                sent=True
                )
        
def test_zero_duration_raises():
    with pytest.raises(InvalidSessionError):
        ClimbingSession(duration_min=0)


def test_future_date_raises():
    tomorrow = datetime.date.today() + datetime.timedelta(days=1)
    with pytest.raises(InvalidSessionError):
        ClimbingSession(date=tomorrow)
    
    