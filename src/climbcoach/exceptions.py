class ClimbCoachError(Exception):
    pass
class InvalidClimbError(ClimbCoachError):
    pass
class InvalidSessionError(ClimbCoachError):
    pass