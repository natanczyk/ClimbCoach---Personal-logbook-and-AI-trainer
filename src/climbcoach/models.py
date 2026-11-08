import datetime
from dataclasses import dataclass
from enum import Enum
from climbcoach.exceptions import InvalidClimbError, InvalidSessionError, InvalidGoalError, InvalidUserError

class Style(Enum):
    BOULDER = "Bouldering"
    LEAD = "Lead"
    SPORT = "Sport"
    

@dataclass
class Climb:
    style:Style
    grade:str
    attempts:int
    sent:bool
    def __post_init__(self)->None:
        try: 
            self.style=Style(self.style)
        except ValueError:
            raise InvalidClimbError(f"Invalid style: {self.style}. Must be one of {[s.value for s in Style]}")
        if self.attempts<1:
            raise InvalidClimbError(f"infalid attempts: {self.attempts}. Must be a positive integer.")
        
    def is_flash(self)->bool:
        return (self.attempts==1 and self.sent) 
    
    
    
    
class ClimbingSession:
    def __init__(self, date=None, duration_min:int=None, location:str=None):
        if date is None:
            date = datetime.date.today()
        if date > datetime.date.today():
            raise InvalidSessionError(f"Session date cannot be in the future: {date}")
        if duration_min is not None and duration_min <= 0:
            raise InvalidSessionError(f"Duration must be positive, got {duration_min}")       
        self.date=date
        self.duration_min = duration_min
        self.location = location
        self.climbs:list[Climb] = []
        
        
    def __str__(self):
        header = f"Climbing took place on {self.date} at {self.location}, took {self.duration_min} minutes"

        if len(self.climbs) == 0:
            return header + " No problems tried."
        return header + " Completed {}/{} problems ({:.0%}).".format(
            self.completed_count(), len(self.climbs), self.completion_rate() 
        )

    def add_climb(self, problem:Climb)->None:
        self.climbs.append(problem)
        

    def completed_count(self)->int:
        count = 0
        for climb in self.climbs:
            if climb.sent:
                count += 1
        return count

    def completion_rate(self)->float:
        if len(self.climbs)==0:
            return 0.0
        return float(self.completed_count()/len(self.climbs))  

    
class Goal:
    def __init__(self, style:Style, target_grade:str, deadline:datetime.date):
        if deadline < datetime.date.today():
            raise InvalidGoalError(f"Deadline cannot be in the past: {deadline}")
        self.style = style
        self.target_grade = target_grade
        self.deadline = deadline
    def days_left(self)->int:
        return (self.deadline - datetime.date.today()).days
    def is_achieved(self, climbs:list[Climb])->bool:
        for climb in climbs:
            if climb.style == self.style and climb.grade == self.target and climb.sent:
                return True
        return False


class User:
    def __init__(self, name:str, email:str):
        if not email or "@" not in email:
            raise InvalidUserError(f"Invalid email: {email}")
        self.name = name
        self.email = email
        self.sessions:list[ClimbingSession] = []
        self.goals = []
    def add_session(self, session:ClimbingSession)->None:
        self.sessions.append(session)   
    def total_climbs(self)->int:
        return sum(len(session.climbs) for session in self.sessions)
    def total_sessions(self)->int:
        return len(self.sessions)
    def all_climbs(self)->list[Climb]:
        return [climb for session in self.sessions for climb in session.climbs] 
    def add_goal(self, goal:Goal)->None:
        self.goals.append(goal)


