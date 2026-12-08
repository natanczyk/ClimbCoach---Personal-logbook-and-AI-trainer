from climbcoach.coach_tools import calculate_progress, get_recent_sessions, get_users_goals
import json
import anthropic
from pydantic import BaseModel


# pydantic

class CoachAdvice(BaseModel):
    advice: str
    focus_areas: list[str]
    next_week_plan: list[str]
    needs_more_data: bool


TOOLS = [
    {
        "name": "get_recent_sessions",
        "description": "Get the athlete's most recent climbing sessions, newest first, "
                       "with every climb (style, grade, attempts, sent). Use this to see "
                       "what they have actually been climbing.",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "How many sessions, 1-20."},
            },
            "required": [],
        },
    },
    {
        "name": "get_users_goals",
        "description": "Get the user's current climbing goals.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "calculate_progress",
        "description": "Calculate the user's progress over the last `weeks` weeks.",
        "input_schema": {
            "type": "object",
            "properties": {
                "weeks": {"type": "integer", "description": "The number of weeks to consider for progress calculation."},
            },
            "required": [],
        },
    },
]

client = anthropic.Anthropic()
MODEL = "claude-haiku-5-5"  
SYSTEM=    ("You are an experienced climbing coach. Use the tools to look at the athlete's "
    "goals, recent sessions and progress before giving advice. Be concrete and "
    "refer to their actual data. Keep it under 150 words.")

TOOL_FUNCTIONS = {
    "get_recent_sessions": get_recent_sessions,
    "get_users_goals": get_users_goals,
    "calculate_progress": calculate_progress,
}

def run_coach(db, user_id: int, user_input: str):
    messages = [{"role":"user", "content": user_input}]
    
    for _ in range(5):
        response = client.messages.parse(model=MODEL, messages=messages, system=SYSTEM, tools=TOOLS, max_tokens=3000, output_format=CoachAdvice)
        messages.append({"role": "assistant", "content": response.content})
        
        if response.stop_reason != "tool_use":
            return response.parsed_output
        
        results=[]
        for block in response.content:
            if block.type == "tool_use":
                tool_name=block.name
                tool_input=block.input
                tool_func=TOOL_FUNCTIONS[tool_name]
                tool_result=tool_func(db, user_id=user_id, **tool_input)
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(tool_result)})
                
        messages.append({"role": "user", "content": results})
    
    return "Sorry, I couldn't give a good answer after 5 tries. Please try again with more specific questions."

