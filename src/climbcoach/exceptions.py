class ClimbCoachError(Exception):
    pass
class InvalidClimbError(ClimbCoachError):
    pass
class InvalidSessionError(ClimbCoachError):
    pass
class InvalidUserError(ClimbCoachError):
    pass
class InvalidGoalError(ClimbCoachError):
    pass