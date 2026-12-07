PRAGMA foreign_keys = ON;

CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    age INTEGER,
    bio TEXT NOT NULL DEFAULT ''
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY,
    sender_id INTEGER NOT NULL REFERENCES users(id),
    message TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT current_timestamp,
    edited_at TIMESTAMP
);

CREATE TABLE replies (
    id INTEGER PRIMARY KEY,
    message_id INTEGER NOT NULL REFERENCES messages(id),
    sender_id INTEGER NOT NULL REFERENCES users(id),
    reply TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT current_timestamp
);

-- Demo accounts and posts for the Class of 2029 Hub (all fictional).
-- Times are stored in UTC; the site shows them in Pacific time.
INSERT INTO users (username, password, bio) VALUES
    ('quail', 'acorn', 'Ath tea regular.'),
    ('wren', 'thistle', ''),
    ('finch', 'poppy', 'Always planning the next group outing.'),
    ('council29', 'maroon29', 'Official updates from the CMC Class of 2029 class council.'),
    ('mia', 'honnold', 'Econ major. Usually on the second floor of Honnold-Mudd.'),
    ('jordan', 'kravis', 'Government major and late-night Kravis regular.');

INSERT INTO messages (sender_id, message, created_at) VALUES
    (2, 'Anyone going to tea at the Ath?', '2026-11-23 20:10:00'),
    (1, 'See you there!', '2026-11-23 20:25:00'),
    (2, 'Meet by the Social Stairs at three.', '2026-11-23 21:05:00'),
    (4, 'Class of 2029 dinner is Friday, Dec 11 at 6:30 in Collins. RSVP on the form in your email by Wednesday.', '2026-12-01 18:00:00'),
    (5, 'Starting a study group for the Intermediate Micro final. Honnold-Mudd, Sunday at 2. Reply if you want in!', '2026-12-02 03:30:00'),
    (6, 'Anyone else pulling a late night in Kravis for Stats? Bringing snacks to the third floor.', '2026-12-03 22:15:00'),
    (4, 'Reminder from your class council: winter formal tickets go on sale Monday at noon. Cocktail attire.', '2026-12-05 19:00:00'),
    (3, 'What''s the plan for "Friday"? Should we all walk over to Collins together?', '2026-12-06 21:40:00');

INSERT INTO replies (message_id, sender_id, reply, created_at) VALUES
    (4, 1, 'Already RSVPed!', '2026-12-01 19:12:00'),
    (5, 6, 'I''m in. I''ll bring my problem sets.', '2026-12-02 04:05:00'),
    (8, 4, 'Meet at the Ath at 6:15 and we will walk over.', '2026-12-06 22:02:00');
