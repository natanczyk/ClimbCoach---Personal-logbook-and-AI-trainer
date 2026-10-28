import datetime
from dataclasses import dataclass

@dataclass
class Climb:
    style:str
    grade:str
    attempts:int
    sent:bool
    def is_flash(self):
        return (self.attempts==1 and self.sent) 
    
    
    
    
    
class ClimbingSession:
    def __init__(self, date=None, duration_min:int=None, location:str=None):
        if date is None:
            self.date = datetime.date.today()
        else:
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