import datetime

class ClimbingSession:
    def __init__(self, date=None, duration_min:int=None, location:str=None):
        if date==None:
            self.date = datetime.date.today()
        else:
            self.date=date
        self.duration_min = duration_min
        self.location = location
        self.problems = []
        self.completed=[]
    def __str__(self):
        header = f"Climbing took place on {self.date} at {self.location}, took {self.duration_min} minutes"
        
        if len(self.problems) == 0:
            return header + " No problems tried."
        return header + " Completed {}/{} problems ({:.0%}).".format(
            len(self.completed), len(self.problems), self.completion_rate()
        )
            
    def add_problem(self, problem:str, completed:bool=True)->None:
        
        self.problems.append(problem)
        if completed:
            self.completed.append(problem)
    def completion_rate(self)->int:
        if len(self.problems)==0:
            return 0
        return float(len(self.completed)/len(self.problems))
    