# ClimbCoach: personal climbing logbook and AI trainer

![tests](https://github.com/natanczyk/ClimbCoach---Personal-logbook-and-AI-trainer/actions/workflows/tests.yml/badge.svg)

ClimbCoach is a REST API with a small web app for logging climbing sessions, with an AI coach that reads your own training data and gives you concrete advice.

You log your sessions and climbs (style, grade, attempts, sent or not) and set a goal like "send my first 7a by March". Then you ask the coach a question. The coach is an LLM agent (Claude) that decides by itself which of your data to look at, calls tools on the database, and answers with structured advice.

## Features

- **Users and login:** registration, passwords hashed with Argon2, JWT login. Every user only sees their own data.
- **Logbook:** create, list, view and delete sessions, and add climbs to a session.
- **Goals:** set a target grade with a deadline, list and delete your goals.
- **Web app:** a single-page frontend at `/` with an overview, sessions, goals and the AI coach. It's one HTML file served by FastAPI, so there is no separate frontend build.
- **AI coach (`POST /coach`):** an agent loop with three tools:
  - `get_recent_sessions`: the latest sessions with every climb
  - `calculate_progress`: sessions, send rate, hardest send and open projects over the last N weeks
  - `get_users_goals`: your goals and how many days are left

  The answer is structured JSON (`advice`, `focus_areas`, `next_week_plan`, `needs_more_data`).
- **Tests:** pytest API tests against a separate test database. The coach is replaced by a fake in tests, so they cost nothing and need no API key.
- **CI:** GitHub Actions runs the tests on every push, with PostgreSQL as a service.
- **Docker:** the API and PostgreSQL start together with one command.

## Tech stack

Python 3.11, FastAPI, Pydantic, SQLAlchemy, PostgreSQL, PyJWT, pwdlib (Argon2), Anthropic Python SDK (Claude), pytest, Docker and Docker Compose, GitHub Actions.

## Quick start with Docker (recommended)

You only need **Git** and **Docker Desktop**. Python and PostgreSQL are not required.

**1. Clone the repo**

```bash
git clone https://github.com/natanczyk/ClimbCoach---Personal-logbook-and-AI-trainer.git
cd ClimbCoach---Personal-logbook-and-AI-trainer
```

**2. Create your `.env`**

```bash
cp .env.example .env
```

Then fill in:

| Variable | What to put there |
|---|---|
| `SECRET_KEY` | Any long random string. It signs the login tokens. |
| `ANTHROPIC_API_KEY` | Your own key from console.anthropic.com. It's only needed for `POST /coach`. |
| `DATABASE_URL` | Can stay empty for Docker. `docker-compose.yml` sets it. |
| `TEST_DATABASE_URL` | Only needed for running the tests locally. |

**3. Start everything**

```bash
docker compose up --build
```

The database tables are created automatically when the API starts.

**4. Open the app**

Go to http://127.0.0.1:8000/ and register an account.

The interactive API docs are at http://127.0.0.1:8000/docs. Register with `POST /register`, click **Authorize** and log in, then try the endpoints.

### Stopping and restarting

| Command | What happens |
|---|---|
| `docker compose down` | Stops and removes the containers. Your data is kept. |
| `docker compose up` | Starts again with your data. |
| `docker compose up --build` | Rebuilds after a code change. |
| `docker compose down -v` | Also deletes the database volume, so all data is gone. |

## Running locally without Docker

You need Python 3.11 and a local PostgreSQL with two databases: `climbcoach` and `climbcoach_test`.

```bash
python -m venv .venv
source .venv/Scripts/activate        # Git Bash on Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                 # set DATABASE_URL, TEST_DATABASE_URL, SECRET_KEY, ANTHROPIC_API_KEY
```

Create the tables once:

```bash
PYTHONPATH=src python -c "from climbcoach.db import Base, engine; Base.metadata.create_all(engine)"
```

Start the API:

```bash
fastapi dev src/climbcoach/api.py
```

Then open http://127.0.0.1:8000/.

## Running the tests

```bash
pytest
```

The tests use the database in `TEST_DATABASE_URL`. They create the tables before each test and drop them afterwards, so the test database should be a separate, empty one. Never point it at your real data.

## Endpoints

| Method and path | What it does |
|---|---|
| `GET /` | The web app |
| `GET /health` | Health check |
| `POST /register` | Create an account |
| `POST /login` | Log in (form data), returns a JWT |
| `GET /users/me` | The logged-in user |
| `GET /sessions`, `POST /sessions` | List or create your sessions |
| `GET /sessions/{id}`, `DELETE /sessions/{id}` | One session, or delete it |
| `POST /sessions/{id}/climbs` | Add a climb to a session |
| `GET /goals`, `POST /goals` | List or create your goals |
| `DELETE /goals/{id}` | Delete a goal |
| `POST /coach` | Ask the AI coach |

## Example: asking the coach

```bash
curl -X POST http://127.0.0.1:8000/coach \
  -H "Authorization: Bearer <your token>" \
  -H "Content-Type: application/json" \
  -d '{"user_input": "What should I focus on next week?"}'
```

Example response (shortened):

```json
{
  "advice": "Your goal is your first 7a outdoors by 2027-03-31 (113 days left). Over the last 4 weeks you logged 3 sessions with a 67% send rate and a hardest send of 6b...",
  "focus_areas": ["Consistent weekly sessions", "Endurance and footwork"],
  "next_week_plan": ["Session 1: 6a-6b volume with quiet feet", "Session 2: 3-4 attempts on the 7a project"],
  "needs_more_data": true
}
```

## Project structure

```
src/climbcoach/
  models.py         domain models (ClimbingSession, Climb, Goal...) and their rules
  exceptions.py     ClimbCoachError and its subclasses
  db.py             SQLAlchemy engine, ORM tables, get_db
  api.py            FastAPI app and all endpoints
  static/index.html the web app (HTML, CSS and JavaScript in one file)
  coach_tools.py    the functions the AI is allowed to call
  coach.py          tool descriptions and the agent loop (run_coach)
tests/              pytest tests (conftest.py sets up the test database)
Dockerfile          builds the API image
docker-compose.yml  API + PostgreSQL
.github/workflows/  CI
```

## How the AI coach works

1. `POST /coach` checks your login and hands your question to `run_coach`.
2. `run_coach` sends the question and the tool descriptions to Claude.
3. Claude answers with a tool request, for example `calculate_progress(weeks=4)`.
4. The code runs that function on the database, always with **your** user id, which the model never chooses, and sends the result back.
5. Steps 3 and 4 repeat until Claude has enough data. It then returns the final advice in the `CoachAdvice` format.
