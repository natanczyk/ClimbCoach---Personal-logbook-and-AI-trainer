from climbcoach.models import ClimbingSession


def test_completion_rate_six_of_eight():
    session = ClimbingSession(duration_min=90, location="Murall")
    for _ in range(6):
        session.add_problem("6a", completed=True)
    for _ in range(2):
        session.add_problem("6b", completed=False)
    result = session.completion_rate()

    
    assert result == 0.75
    assert result == 0.6