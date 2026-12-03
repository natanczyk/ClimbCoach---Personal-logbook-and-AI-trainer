import pytest

def test_register_user(client):
    response = client.post("/register", json={"email": "test_1@example.com", "password": "password123"})
    assert response.status_code == 201
    assert response.json()["email"] == "test_1@example.com"
    assert "password" not in response.json() 
    
    
    
