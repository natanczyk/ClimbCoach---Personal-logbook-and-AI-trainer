import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from climbcoach.api import app
from climbcoach.db import Base, get_db

engine = create_engine(os.environ["TEST_DATABASE_URL"])

@pytest.fixture()
def client():
    Base.metadata.create_all(engine)
    def override_get_db():
        with Session(engine) as session:
            yield session
            
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)  
    
    