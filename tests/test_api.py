# --- helpers: small functions so each test stays short ---
from climbcoach.coach import CoachAdvice

def register(client, email, password="pw123"):
    return client.post("/register", json={"email": email, "password": password})


def login(client, email, password="pw123"):
    response = client.post("/login", data={"username": email, "password": password})  # data= sends form data
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}      # the header for protected endpoints


# --- tests ---

def test_register_user(client):
    response = register(client, "a@test.com")
    assert response.status_code == 201
    assert response.json()["email"] == "a@test.com"
    assert "password_hash" not in response.json()


def test_register_twice_gives_409(client):
    register(client, "a@test.com")
    response = register(client, "a@test.com")
    assert response.status_code == 409


def test_login_wrong_password_gives_401(client):
    register(client, "a@test.com")
    response = client.post("/login", data={"username": "a@test.com", "password": "wrong"})
    assert response.status_code == 401


def test_sessions_without_token_gives_401(client):
    response = client.get("/sessions")
    assert response.status_code == 401


def test_create_and_list_own_session(client):
    register(client, "a@test.com")
    headers = login(client, "a@test.com")

    response = client.post("/sessions", json={"location": "Boulderwelt"}, headers=headers)
    assert response.status_code == 201

    sessions = client.get("/sessions", headers=headers).json()
    assert len(sessions) == 1
    assert sessions[0]["location"] == "Boulderwelt"


def test_user_cannot_see_other_users_session(client):
    register(client, "natan@test.com")
    register(client, "anna@test.com")
    natan = login(client, "natan@test.com")
    anna = login(client, "anna@test.com")

    session_id = client.post("/sessions", json={"location": "Flatanger"}, headers=natan).json()["id"]

    assert client.get(f"/sessions/{session_id}", headers=anna).status_code == 404
    assert client.get("/sessions", headers=anna).json() == []


def test_invalid_duration_gives_422(client):
    register(client, "a@test.com")
    headers = login(client, "a@test.com")
    response = client.post("/sessions", json={"duration_min": -5}, headers=headers)
    assert response.status_code == 422
    
    



def fake_run_coach(db, user_id, user_input):
    return CoachAdvice(advice="Climb more.", focus_areas=["footwork"],
                       next_week_plan=["Session 1: volume"], needs_more_data=True)


def test_coach_returns_advice(client, monkeypatch):
    monkeypatch.setattr("climbcoach.api.run_coach", fake_run_coach)   # swap the real one out
    register(client, "a@test.com")
    headers = login(client, "a@test.com")

    response = client.post("/coach", json={"user_input": "help"}, headers=headers)

    assert response.status_code == 200
    assert response.json()["focus_areas"] == ["footwork"]


def test_coach_without_token_gives_401(client):
    assert client.post("/coach", json={"user_input": "help"}).status_code == 401

# --- frontend + goals ---

def test_frontend_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "ClimbCoach" in response.text


def test_create_list_and_delete_goal(client):
    register(client, "a@test.com")
    headers = login(client, "a@test.com")

    response = client.post("/goals", json={"target_grade": "7a", "deadline": "2099-01-01"}, headers=headers)
    assert response.status_code == 201
    goal_id = response.json()["id"]

    goals = client.get("/goals", headers=headers).json()
    assert [g["target_grade"] for g in goals] == ["7a"]

    assert client.delete(f"/goals/{goal_id}", headers=headers).status_code == 200
    assert client.get("/goals", headers=headers).json() == []


def test_goal_in_the_past_gives_422(client):
    register(client, "a@test.com")
    headers = login(client, "a@test.com")
    response = client.post("/goals", json={"target_grade": "7a", "deadline": "2000-01-01"}, headers=headers)
    assert response.status_code == 422


def test_cannot_delete_someone_elses_goal(client):
    register(client, "a@test.com")
    register(client, "b@test.com")
    headers_a = login(client, "a@test.com")
    headers_b = login(client, "b@test.com")
    goal_id = client.post("/goals", json={"target_grade": "7a", "deadline": "2099-01-01"}, headers=headers_a).json()["id"]

    assert client.delete(f"/goals/{goal_id}", headers=headers_b).status_code == 404
