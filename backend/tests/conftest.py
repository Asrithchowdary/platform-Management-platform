import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(
    bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
)


@pytest.fixture(autouse=True)
def _schema():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def register(client):
    counter = {"n": 0}

    def _register(username: str | None = None, email: str | None = None, password="Password123!"):
        counter["n"] += 1
        username = username or f"user{counter['n']}"
        email = email or f"{username}@example.com"
        response = client.post(
            "/api/v1/auth/register",
            json={"username": username, "email": email, "password": password},
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _register


@pytest.fixture
def auth_header():
    def _header(token_response: dict) -> dict:
        return {"Authorization": f"Bearer {token_response['access_token']}"}

    return _header


@pytest.fixture
def create_project(client, auth_header):
    def _create(token_response: dict, name: str = "Project") -> dict:
        response = client.post(
            "/api/v1/projects",
            json={"name": name, "description": "A test project"},
            headers=auth_header(token_response),
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create


@pytest.fixture
def add_member(client, auth_header):
    def _add(project_id: int, token_response: dict, email: str):
        response = client.post(
            f"/api/v1/projects/{project_id}/members",
            json={"email": email},
            headers=auth_header(token_response),
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _add
