"""Graded tests for the final project. Run with: python -m pytest

Every test builds its own app with a fresh database in a temporary folder,
so running the tests never touches social.db or the demo accounts.
"""
from fastapi.testclient import TestClient
from app import create_app


def sign_up(client, username, password):
    return client.post("/create_user", data={
        "username": username, "password": password, "confirm": password})


def log_in(client, username, password):
    return client.post("/login", data={"username": username, "password": password})


def newest_post(page_html):
    """Return the HTML of the first <article> on the page, which is the newest post."""
    start = page_html.index("<article")
    end = page_html.index("</article>", start)
    return page_html[start:end]


def is_logged_in(client):
    """The Log Out link only appears in the menu for a signed-in member."""
    return '<a href="/logout">Log Out</a>' in client.get("/").text


def test_sign_up_log_in_and_post(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        sign_up(client, "test_stag", "maroon")
        log_in(client, "test_stag", "maroon")
        client.post("/create_message", data={"message": "Study group at Honnold tonight"})

        post = newest_post(client.get("/").text)
        assert "Study group at Honnold tonight" in post
        assert "test_stag" in post


def test_rejected_requests(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        sign_up(client, "test_stag", "maroon")

        # A wrong password leaves the visitor logged out.
        response = log_in(client, "test_stag", "wrong-password")
        assert "Login failed" in response.text
        assert "session" not in client.cookies
        assert not is_logged_in(client)

        # A logged-out visitor's post never reaches the feed.
        response = client.post("/create_message", data={"message": "Sneaky post"})
        assert response.status_code == 403
        assert "Sneaky post" not in client.get("/").text


def test_sql_injection_fails(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        sign_up(client, "test_stag", "maroon")

        # These would skip the password check if the query pasted in the text.
        log_in(client, "test_stag' --", "anything")
        assert not is_logged_in(client)
        log_in(client, "' OR '1'='1", "' OR '1'='1")
        assert not is_logged_in(client)

        # The account's real credentials still work.
        log_in(client, "test_stag", "maroon")
        assert is_logged_in(client)
