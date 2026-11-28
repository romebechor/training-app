-- schema_postgres.sql
-- מבנה מסד הנתונים הזהה, אבל בתחביר שמתאים ל-PostgreSQL (לשימוש בפריסה האמיתית ב-Render+Neon).
-- ההבדלים העיקריים מול schema_sqlite.sql: SERIAL במקום AUTOINCREMENT, וסוגי טקסט/זמן של Postgres.

CREATE TABLE IF NOT EXISTS profiles (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    goal TEXT NOT NULL,
    experience_level TEXT NOT NULL DEFAULT 'beginner',
    days_per_week INTEGER NOT NULL DEFAULT 3,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS exercises (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    muscle_group TEXT NOT NULL,
    equipment TEXT,
    goal_tags TEXT NOT NULL DEFAULT 'all'
);

CREATE TABLE IF NOT EXISTS programs (
    id SERIAL PRIMARY KEY,
    profile_id INTEGER NOT NULL REFERENCES profiles(id),
    goal TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS program_days (
    id SERIAL PRIMARY KEY,
    program_id INTEGER NOT NULL REFERENCES programs(id),
    day_number INTEGER NOT NULL,
    day_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS program_exercises (
    id SERIAL PRIMARY KEY,
    day_id INTEGER NOT NULL REFERENCES program_days(id),
    exercise_id INTEGER NOT NULL REFERENCES exercises(id),
    sets INTEGER NOT NULL,
    reps TEXT NOT NULL,
    order_index INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS weight_logs (
    id SERIAL PRIMARY KEY,
    profile_id INTEGER NOT NULL REFERENCES profiles(id),
    log_date TEXT NOT NULL,
    weight_kg REAL NOT NULL,
    note TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS workout_logs (
    id SERIAL PRIMARY KEY,
    profile_id INTEGER NOT NULL REFERENCES profiles(id),
    program_day_id INTEGER NOT NULL REFERENCES program_days(id),
    workout_date TEXT NOT NULL,
    avg_heart_rate INTEGER,
    calories_burned INTEGER,
    note TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id SERIAL PRIMARY KEY,
    profile_id INTEGER NOT NULL REFERENCES profiles(id),
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);
