# Class of 2029 Hub

A message board for the CMC Class of 2029. Classmates post class council updates, class events, and finals study groups, and reply to each other's posts.

**Live site:** https://class-of-2029-hub.onrender.com/

## Features to grade

| Feature | Points |
| --- | --- |
| Edit and delete posts | 5 |
| Profiles | 5 |
| Search | 5 |
| Replies (extra credit) | 4 |

Required parts (graded by Gradescope): home feed, sign up, log in, post a message, log out.

## Run it on your computer

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python db_create.py
python -m uvicorn app:app --reload
```

Then open http://127.0.0.1:8000/. `python db_create.py` creates `social.db` from `schema.sql` with the demo accounts and posts. If `social.db` already exists, it keeps everything in it. The server also creates the database on start if it's missing.

## Run the tests

```bash
python -m pytest
```

Each test calls `create_app(tmp_path / "test.db")`, so it gets its own empty database in a temporary folder. The tests never open `social.db`, so the demo accounts and posts stay put no matter how many times the tests run.

- `test_app.py`: sign up, log in, and post; rejected requests; SQL injection
- `test_features.py`: edit and delete, someone else's post, profiles, search, replies, escaping
- `test_setup.py`: the starter's database check

## Demo accounts

| Username | Password |
| --- | --- |
| council29 | maroon29 |
| mia | honnold |
| jordan | kravis |
| quail | acorn |
| wren | thistle |
| finch | poppy |

These are fictional accounts for the demo.

## After a Render reset

Nothing to do by hand. Render's free service can erase `social.db` when it sleeps or restarts. On the next start, `initialize_database` sees the file is missing and rebuilds it from `schema.sql`, which includes all the demo accounts, posts, and replies above.

## Bug to catch during the demo

In `app.py`, inside `create_message`, change

```python
(user["id"], message))
```

to

```python
(user["id"], message.upper()))
```

Then run `python -m pytest test_app.py`. `test_sign_up_log_in_and_post` fails because the feed no longer shows the exact text that was posted. Undo the change and run the same command again to see it pass.
