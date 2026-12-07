"""Tests for the features I chose: edit/delete, profiles, search, and replies."""
import re
from fastapi.testclient import TestClient
from app import create_app
from test_app import sign_up, log_in, newest_post


def post_message(client, text):
    """Post a message and return its id from the feed."""
    page = client.post("/create_message", data={"message": text}).text
    return re.search(r'data-message-id="(\d+)"', newest_post(page)).group(1)


def test_edit_and_delete_own_post(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        sign_up(client, "test_stag", "maroon")
        log_in(client, "test_stag", "maroon")
        post_id = post_message(client, "Formal tickets at noon")

        page = client.post(f"/edit_message/{post_id}", data={"message": "Formal tickets at 1pm"}).text
        assert "Formal tickets at 1pm" in page
        assert "(edited)" in newest_post(page)

        page = client.post(f"/delete_message/{post_id}").text
        assert "Formal tickets at 1pm" not in page


def test_cannot_change_someone_elses_post(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        sign_up(client, "owner", "pw1")
        sign_up(client, "intruder", "pw2")
        log_in(client, "owner", "pw1")
        post_id = post_message(client, "My original post")

        log_in(client, "intruder", "pw2")
        assert client.post(f"/edit_message/{post_id}", data={"message": "hacked"}).status_code == 403
        assert client.post(f"/delete_message/{post_id}").status_code == 403
        assert "My original post" in client.get("/").text


def test_profile_description(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        sign_up(client, "test_stag", "maroon")
        log_in(client, "test_stag", "maroon")
        page = client.post("/edit_profile", data={"bio": "Class of 2029 VP"}).text
        assert "Class of 2029 VP" in page


def test_search(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        sign_up(client, "test_stag", "maroon")
        log_in(client, "test_stag", "maroon")
        post_message(client, "Who has notes for the zebra lecture?")

        assert "zebra lecture" in client.get("/search", params={"q": "ZEBRA"}).text
        assert "No posts match" in client.get("/search", params={"q": "giraffe"}).text


def test_reply_shows_under_post(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        sign_up(client, "test_stag", "maroon")
        log_in(client, "test_stag", "maroon")
        post_id = post_message(client, "Dinner at Collins?")

        page = client.post(f"/reply/{post_id}", data={"reply": "Count me in"}).text
        thread_start = page.index(f'data-message-id="{post_id}"')
        assert "Count me in" in page[thread_start:page.index("</section>", thread_start)]


def test_user_text_is_escaped(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        sign_up(client, "test_stag", "maroon")
        log_in(client, "test_stag", "maroon")
        post_message(client, "<script>alert('hi')</script>")

        page = client.get("/").text
        assert "<script>alert" not in page
        assert "&lt;script&gt;" in page
