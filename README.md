# Class of 2029 Hub

Message board for the CMC Class of 2029 (class council updates, class events, finals study groups).

Live site: https://class-of-2029-hub.onrender.com/

## Features to grade

- Edit and delete posts (5)
- Profiles (5)
- Search (5)
- Replies, extra credit (4)

## Running it

```
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python db_create.py
python -m uvicorn app:app --reload
```

db_create.py makes social.db from schema.sql if it doesn't exist yet. The server also does this when it starts.

## Tests

```
python -m pytest
```

Each test uses create_app(tmp_path / "test.db") so it gets its own database and never touches social.db.

## Demo accounts

- council29 / maroon29
- mia / honnold
- jordan / kravis
- quail / acorn
- wren / thistle
- finch / poppy

## Render reset

If Render wipes social.db, the app rebuilds it from schema.sql on the next start, and the demo accounts, posts, and replies come back with it.

## Demo bug

In create_message in app.py, change `(user["id"], message))` to `(user["id"], message.upper()))` and run `python -m pytest test_app.py`. test_sign_up_log_in_and_post fails. Change it back and it passes.
