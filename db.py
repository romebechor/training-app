# -*- coding: utf-8 -*-
"""
db.py
------
שכבת גישה למסד הנתונים, שיודעת לעבוד עם שני מסדי נתונים שונים בלי לשנות קוד
בשאר האפליקציה:

1. SQLite (קובץ מקומי training.db) - לפיתוח ולבדיקות, כולל כאן בסביבת הלימוד.
2. PostgreSQL (למשל ב-Neon) - לשימוש בפריסה האמיתית באינטרנט (Render וכו').

איך זה עובד: אם יש משתנה סביבה בשם DATABASE_URL שמתחיל ב-postgres, מתחברים ל-Postgres.
אחרת, נופלים חזרה (fallback) ל-SQLite המקומי. כך אפשר לפתח ולבדוק הכול במחשב,
ולהעלות לאוויר בלי לשנות אף שורת קוד - רק להגדיר משתנה סביבה.

זהו דפוס מוכר בשם "12-factor app": הגדרות (כמו כתובת מסד הנתונים) מגיעות מהסביבה,
ולא מקובעות (hardcoded) בקוד.
"""
import os
import sqlite3
from datetime import datetime, timezone

from flask import g

SQLITE_PATH = "training.db"


def _database_url():
    return os.environ.get("DATABASE_URL", "")


def is_postgres():
    return _database_url().startswith("postgres")


def now_iso():
    """חותמת זמן אחידה (UTC) - מחושבת בפייתון כדי שתתנהג זהה בשני מסדי הנתונים."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Db:
    """
    עטיפה דקה סביב החיבור, כדי שבשאר הקוד (app.py, logic.py) נוכל לכתוב
    תמיד db.execute("... WHERE id = ?", (x,)) - בלי להתעסק אם זה SQLite או Postgres.
    """

    def __init__(self, conn, postgres):
        self.conn = conn
        self.postgres = postgres

    def execute(self, query, params=()):
        if self.postgres:
            query = query.replace("?", "%s")
        cur = self.conn.cursor()
        cur.execute(query, params)
        return cur

    def commit(self):
        self.conn.commit()

    def close(self):
        self.conn.close()

    def insert_returning_id(self, table, data):
        """
        מכניס שורה חדשה לטבלה 'table' עם הערכים ב-data (dict), ומחזיר את ה-id החדש.
        זה המקום היחיד שבו ההבדל בין SQLite ל-Postgres מטופל (RETURNING id מול lastrowid),
        כדי שבכל שאר הקוד לא נצטרך לחשוב על זה.
        """
        columns = list(data.keys())
        values = [data[c] for c in columns]
        placeholders = ", ".join(["?"] * len(columns))
        col_list = ", ".join(columns)

        if self.postgres:
            cur = self.execute(
                f"INSERT INTO {table} ({col_list}) VALUES ({placeholders}) RETURNING id",
                values,
            )
            new_id = cur.fetchone()["id"]
        else:
            cur = self.execute(
                f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})",
                values,
            )
            new_id = cur.lastrowid

        self.commit()
        return new_id


def get_db():
    if "db" not in g:
        url = _database_url()
        if url.startswith("postgres"):
            import psycopg2
            import psycopg2.extras

            conn = psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)
            g.db = Db(conn, postgres=True)
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            g.db = Db(conn, postgres=False)
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    schema_file = "schema_postgres.sql" if db.postgres else "schema_sqlite.sql"
    with open(schema_file, "r", encoding="utf-8") as f:
        script = f.read()
    if db.postgres:
        # psycopg2 לא תומך ב-executescript - מריצים כל פקודה בנפרד
        cur = db.conn.cursor()
        cur.execute(script)
    else:
        db.conn.executescript(script)
    db.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
