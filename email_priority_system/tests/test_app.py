import os, sys, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app
from database.models import Feedback

@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path/'t.db'}"})
    c = app.test_client()
    c.post("/register", data={"username": "tester", "email": "t@x.com", "password": "secret1"})
    c.post("/login", data={"username": "tester", "password": "secret1"})
    c.app_ctx = app; return c

def add(c, sub, body): return c.post("/emails/add", data={"sender": "a@b.com", "subject": sub, "body": body}, follow_redirects=True)

def test_login_required():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    assert app.test_client().get("/dashboard").status_code == 302

def test_predictions(client):
    assert b"Predicted: Urgent" in add(client, "URGENT: server outage needs immediate action", "Respond immediately, fix within two hours.").data
    assert b"Predicted: Important" in add(client, "Please review project report", "Kindly review and reply by the end of this week.").data
    assert b"Predicted: Normal" in add(client, "Weekly digest: campus events", "Summary of news, no action needed.").data

def test_search_filter_feedback_reports(client):
    add(client, "URGENT: payment failure needs immediate action", "Respond immediately.")
    add(client, "Newsletter: lunch menu", "Sharing information for your reference.")
    assert b"payment failure" in client.get("/inbox?priority=Urgent").data
    assert b"lunch menu" not in client.get("/inbox?priority=Urgent").data
    assert b"lunch menu" in client.get("/inbox?q=lunch").data
    client.post("/emails/2/feedback", data={"label": "Urgent"})
    with client.app_ctx.app_context(): assert Feedback.query.count() == 1
    assert client.get("/reports").status_code == 200
    assert client.get("/dashboard").status_code == 200
