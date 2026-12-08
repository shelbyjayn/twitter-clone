"""Class of 2029 Hub: a message board for the CMC Class of 2029."""
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import secrets
import sqlite3
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from db_create import initialize_database

HERE = Path(__file__).resolve().parent
try:
    PACIFIC = ZoneInfo("America/Los_Angeles")
except ZoneInfoNotFoundError:
    # Some computers (like the Gradescope autograder) have no time zone data.
    # There, show times in UTC instead of crashing.
    PACIFIC = timezone.utc


@contextmanager
def connect(request):
    """Use with connect(request) as db to save changes and close the connection."""
    connection = sqlite3.connect(request.app.state.database_path)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def readable_time(timestamp):
    """Turn a SQLite UTC timestamp into Pacific time, like 'December 07, 2026 at 02:16 PM'."""
    when = datetime.fromisoformat(timestamp).replace(tzinfo=timezone.utc)
    return when.astimezone(PACIFIC).strftime("%B %d, %Y at %I:%M %p")


def create_app(database_path="social.db"):
    # Initialization waits until the server or TestClient starts this app.
    # Importing this module does not open the normal database.
    @asynccontextmanager
    async def lifespan(app):
        initialize_database(app.state.database_path)
        yield

    app = FastAPI(lifespan=lifespan)
    app.state.database_path = Path(database_path).resolve()
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")
    # Lets templates write {{ post['created_at'] | readable_time }}
    templates.env.filters["readable_time"] = readable_time

    # Maps each login token (stored in the visitor's "session" cookie) to a username.
    # It lives inside create_app, so every test app starts with no one logged in.
    sessions = {}

    def current_user(request):
        """Return the signed-in member's row (id, username, bio), or None for a visitor."""
        username = sessions.get(request.cookies.get("session"))
        if username is None:
            return None
        with connect(request) as db:
            return db.execute(
                "SELECT id, username, bio FROM users WHERE username = ?",
                (username,)).fetchone()

    def page(request, name, status_code=200, **context):
        """Render a template. Every page gets `user`, so the menu knows who is signed in."""
        context["user"] = current_user(request)
        return templates.TemplateResponse(
            request=request, name=name, context=context, status_code=status_code)

    def error_page(request, status_code, error):
        return page(request, "error.html", status_code=status_code, error=error)

    def check_owner(request, user, message_id):
        """Return an error page unless the signed-in member wrote this post."""
        if user is None:
            return error_page(request, 403, "Log in to change your posts.")
        with connect(request) as db:
            post = db.execute(
                "SELECT sender_id FROM messages WHERE id = ?", (message_id,)).fetchone()
        if post is None:
            return error_page(request, 404, "That post doesn't exist.")
        if post["sender_id"] != user["id"]:
            return error_page(request, 403, "You can only change your own posts.")
        return None

    @app.get("/health")
    def health():
        return {"status": "ready"}

    # ---------- Home feed ----------

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request):
        with connect(request) as db:
            posts = db.execute("""
                SELECT messages.id, messages.message, messages.created_at,
                       messages.edited_at, users.id AS user_id, users.username
                FROM messages
                JOIN users ON messages.sender_id = users.id
                ORDER BY messages.created_at DESC, messages.id DESC
            """).fetchall()
            reply_rows = db.execute("""
                SELECT replies.message_id, replies.reply, replies.created_at,
                       users.id AS user_id, users.username
                FROM replies
                JOIN users ON replies.sender_id = users.id
                ORDER BY replies.created_at, replies.id
            """).fetchall()

        # Group the replies by the post they answer: {message_id: [reply, reply, ...]}
        replies = {}
        for reply in reply_rows:
            replies.setdefault(reply["message_id"], []).append(reply)

        return page(request, "index.html", posts=posts, replies=replies)

    # ---------- Accounts ----------

    @app.get("/create_user", response_class=HTMLResponse)
    def signup_page(request: Request):
        return page(request, "create_user.html")

    @app.post("/create_user", response_class=HTMLResponse)
    def signup(request: Request, username: str = Form(""),
               password: str = Form(""), confirm: str = Form("")):
        username = username.strip()
        with connect(request) as db:
            taken = db.execute(
                "SELECT id FROM users WHERE username = ?", (username,)).fetchone()

        error = None
        if not username or not password:
            error = "Enter a username and a password."
        elif password != confirm:
            error = "The passwords don't match. Type the same password in both boxes."
        elif taken:
            error = f"The username {username} is taken. Try a different one."

        if error:
            return page(request, "create_user.html", status_code=400,
                        error=error, username=username)

        with connect(request) as db:
            db.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                       (username, password))
        return RedirectResponse("/login?new=1", status_code=303)

    @app.get("/login", response_class=HTMLResponse)
    def login_page(request: Request, new: str = ""):
        return page(request, "login.html", new=new)

    @app.post("/login", response_class=HTMLResponse)
    def login(request: Request, username: str = Form(""), password: str = Form("")):
        username = username.strip()
        with connect(request) as db:
            match = db.execute(
                "SELECT id FROM users WHERE username = ? AND password = ?",
                (username, password)).fetchone()

        if match is None:
            return page(request, "login.html", status_code=400,
                        error="Login failed. Check your username and password.",
                        username=username)

        token = secrets.token_urlsafe(32)
        sessions[token] = username
        response = RedirectResponse("/", status_code=303)
        response.set_cookie("session", token, httponly=True, samesite="lax")
        return response

    @app.get("/logout", response_class=HTMLResponse)
    def logout(request: Request):
        sessions.pop(request.cookies.get("session"), None)
        response = page(request, "logout.html")
        response.delete_cookie("session")
        return response

    # ---------- Posting ----------

    @app.get("/create_message", response_class=HTMLResponse)
    def create_message_page(request: Request):
        if current_user(request) is None:
            return RedirectResponse("/login", status_code=303)
        return page(request, "create_message.html")

    @app.post("/create_message", response_class=HTMLResponse)
    def create_message(request: Request, message: str = Form("")):
        user = current_user(request)
        if user is None:
            return error_page(request, 403, "Log in before you post.")
        if not message.strip():
            return page(request, "create_message.html", status_code=400,
                        error="Write something before you post.")

        with connect(request) as db:
            db.execute("INSERT INTO messages (sender_id, message) VALUES (?, ?)",
                       (user["id"], message))
        return RedirectResponse("/", status_code=303)

    # ---------- Feature: edit and delete posts ----------

    @app.get("/edit_message/{message_id}", response_class=HTMLResponse)
    def edit_message_page(request: Request, message_id: int):
        problem = check_owner(request, current_user(request), message_id)
        if problem:
            return problem
        with connect(request) as db:
            post = db.execute(
                "SELECT id, message FROM messages WHERE id = ?", (message_id,)).fetchone()
        return page(request, "edit_message.html", post=post)

    @app.post("/edit_message/{message_id}", response_class=HTMLResponse)
    def edit_message(request: Request, message_id: int, message: str = Form("")):
        user = current_user(request)
        problem = check_owner(request, user, message_id)
        if problem:
            return problem
        if not message.strip():
            return page(request, "edit_message.html", status_code=400,
                        post={"id": message_id, "message": message},
                        error="A post can't be empty. Delete it instead.")

        with connect(request) as db:
            db.execute("""
                UPDATE messages SET message = ?, edited_at = CURRENT_TIMESTAMP
                WHERE id = ? AND sender_id = ?
            """, (message, message_id, user["id"]))
        return RedirectResponse(f"/#post-{message_id}", status_code=303)

    @app.post("/delete_message/{message_id}", response_class=HTMLResponse)
    def delete_message(request: Request, message_id: int):
        user = current_user(request)
        problem = check_owner(request, user, message_id)
        if problem:
            return problem

        with connect(request) as db:
            db.execute("DELETE FROM replies WHERE message_id = ?", (message_id,))
            db.execute("DELETE FROM messages WHERE id = ? AND sender_id = ?",
                       (message_id, user["id"]))
        return RedirectResponse("/", status_code=303)

    # ---------- Feature: profiles ----------

    @app.get("/user/{user_id}", response_class=HTMLResponse)
    def profile(request: Request, user_id: int):
        with connect(request) as db:
            member = db.execute(
                "SELECT id, username, bio FROM users WHERE id = ?", (user_id,)).fetchone()
            posts = db.execute("""
                SELECT messages.id, messages.message, messages.created_at,
                       messages.edited_at, users.id AS user_id, users.username
                FROM messages
                JOIN users ON messages.sender_id = users.id
                WHERE users.id = ?
                ORDER BY messages.created_at DESC, messages.id DESC
                LIMIT 20
            """, (user_id,)).fetchall()

        if member is None:
            return error_page(request, 404, "That member doesn't exist.")
        return page(request, "profile.html", member=member, posts=posts)

    @app.post("/edit_profile", response_class=HTMLResponse)
    def edit_profile(request: Request, bio: str = Form("")):
        user = current_user(request)
        if user is None:
            return error_page(request, 403, "Log in to edit your profile.")

        # Only the signed-in member's own row is updated, so no one can edit another profile.
        with connect(request) as db:
            db.execute("UPDATE users SET bio = ? WHERE id = ?", (bio.strip(), user["id"]))
        return RedirectResponse(f"/user/{user['id']}", status_code=303)

    # ---------- Feature: search ----------

    @app.get("/search", response_class=HTMLResponse)
    def search(request: Request, q: str = "", author: str = ""):
        q = q.strip()
        searched = bool(q or author)
        posts = []
        with connect(request) as db:
            members = db.execute("SELECT username FROM users ORDER BY username").fetchall()
            if searched:
                # When no author is picked, author is '' and every author matches.
                posts = db.execute("""
                    SELECT messages.id, messages.message, messages.created_at,
                           messages.edited_at, users.id AS user_id, users.username
                    FROM messages
                    JOIN users ON messages.sender_id = users.id
                    WHERE messages.message LIKE ?
                      AND (? = '' OR users.username = ?)
                    ORDER BY messages.created_at DESC, messages.id DESC
                """, (f"%{q}%", author, author)).fetchall()

        return page(request, "search.html", q=q, author=author,
                    members=members, posts=posts, searched=searched)

    # ---------- Extra credit: replies ----------

    @app.post("/reply/{message_id}", response_class=HTMLResponse)
    def add_reply(request: Request, message_id: int, reply: str = Form("")):
        user = current_user(request)
        if user is None:
            return error_page(request, 403, "Log in to reply.")
        if not reply.strip():
            return error_page(request, 400, "Write something before you reply.")

        with connect(request) as db:
            post = db.execute(
                "SELECT id FROM messages WHERE id = ?", (message_id,)).fetchone()
        if post is None:
            return error_page(request, 404, "That post doesn't exist.")

        with connect(request) as db:
            db.execute(
                "INSERT INTO replies (message_id, sender_id, reply) VALUES (?, ?, ?)",
                (message_id, user["id"], reply))
        return RedirectResponse(f"/#post-{message_id}", status_code=303)

    return app


app = create_app()
