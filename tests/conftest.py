"""pytest fixtures."""
import os, sys, pytest


@pytest.fixture
def app():
    os.environ["FLASK_SECRET"] = "test-secret"
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
    from dashboard import app
    app.config["TESTING"] = True
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_client(client):
    with client.session_transaction() as s:
        s["user_id"], s["role"] = "alice", "admin"
    return client


@pytest.fixture
def manager_client(client):
    with client.session_transaction() as s:
        s["user_id"], s["role"], s["team_ids"] = "bob", "manager", [1, 2, 3]
    return client


@pytest.fixture
def employee_client(client):
    with client.session_transaction() as s:
        s["user_id"], s["role"] = "carol", "employee"
    return client
