import os
from pyexpat.errors import messages
import anthropic
from dotenv import load_dotenv
import json
from pydantic import BaseModel
from climbcoach.coach_tools import calculate_progress, get_recent_sessions, get_users_goals
from climbcoach.db import Session, engine
from sqlalchemy.orm import Session
from climbcoach.db import engine
from climbcoach.coach import run_coach



# load_dotenv()
# claude_api_key = os.getenv("ANTHROPIC_API_KEY")
# client= anthropic.Anthropic(api_key=claude_api_key)


# SESSIONS = [{'date': "2023-01-01", 'duration_min': 120, 'location': "Boulderwelt", 'climbs': ["6a", "6b", "6c"]}, 
#             {'date': "2023-01-02", 'duration_min': 90, 'location': "Flatanger", 'climbs': ["6a", "6b"]},
#             {'date': "2023-01-03", 'duration_min': 60, 'location': "Magic Wood", 'climbs': ["5c"]}]

# CONTENT = f"My recent sessions:\n{json.dumps(SESSIONS, indent=2)}\n\nWhat should I focus on next week?"




# class Coachadvice(BaseModel):
#     advice: str
#     focus_areas: list[str]
#     next_week_plan: list[str]
#     needs_more_data: bool
    
    
# response = client.messages.parse(
#     model="claude-haiku-5-5",
#     max_tokens=1000,
#     system="You are an experienced climbing coach. Give concrete, practical advice based on the athlete's data. Keep it under 150 words. If the data is too thin to judge, say so.",
#     messages=[{"role": "user", "content": CONTENT}],
#     output_format=Coachadvice,
# )


    


# for block in response.content:
#     if block.type == "text":
#         print(block.text)
        
# advice = response.parsed_output       
# print("Summary:", advice.advice)
# print("Focus:", advice.focus_areas)
# for i, day in enumerate(advice.next_week_plan, start=1):
#     print(f"  Session {i}: {day}")
    
# print("Needs more data:", advice.needs_more_data)
# print(advice.model_dump_json(indent=2))

# with Session(engine) as db:
    # print(get_recent_sessions(db, user_id=1, limit=3))
    # print(calculate_progress(db, user_id=1, weeks=4))
    # print(get_users_goals(db, user_id=1))
    
with Session(engine) as db:
    answer = run_coach(db, user_id=1, user_input="What should I focus on next week?")
    print(answer)
    


