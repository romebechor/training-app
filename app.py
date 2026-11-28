# -*- coding: utf-8 -*-
"""
app.py
------
האפליקציה המלאה: תוכנית אימונים אישית, צ'ק-ליסט שבועי עם דופק/קלוריות (ידני,
כי גרמין נדחה לשלב הבא), תמונת מצב שבועית לפי קבוצות שריר, מעקב משקל,
צ'אט עם סוכן אימון (Claude API), ו-API מאובטח לדוח השבועי שנשלח במייל.

הרצה מקומית:
    flask --app app init-db
    python app.py
    פותחים http://localhost:5050
"""
import os
from datetime import date

try:
    # בפריסה אמיתית (Render) מגדירים משתני סביבה בממשק שלהם - אין צורך בקובץ .env.
    # מקומית, זה נותן אפשרות נוחה לשמור סודות (כמו מפתח API) בקובץ .env ולא בקוד.
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort

import db
import coach
from seed_data import GOALS, EXERCISES, SPLITS
from logic import generate_program, save_program, compute_weekly_report, week_range

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
db.init_app(app)


def seed_exercises():
    conn = db.get_db()
    existing = conn.execute("SELECT COUNT(*) AS c FROM exercises").fetchone()["c"]
    if existing == 0:
        for ex in EXERCISES:
            conn.execute(
                "INSERT INTO exercises (name, muscle_group, equipment, goal_tags) VALUES (?, ?, ?, ?)",
                (ex["name"], ex["muscle_group"], ex["equipment"], ex["goal_tags"]),
            )
        conn.commit()


@app.cli.command("init-db")
def init_db_command():
    db.init_db()
    seed_exercises()
    print("מסד הנתונים אותחל וזורע בהצלחה!")


def get_active_profile(conn):
    """הפרופיל הפעיל הוא האחרון שנוצר - האפליקציה בנויה לשימוש אישי (לא רב-משתמשים)."""
    return conn.execute("SELECT * FROM profiles ORDER BY id DESC LIMIT 1").fetchone()


def get_active_program(conn, profile_id):
    return conn.execute(
        "SELECT * FROM programs WHERE profile_id = ? ORDER BY id DESC LIMIT 1",
        (profile_id,),
    ).fetchone()


# ---------- דף הבית / ניתוב ----------

@app.route("/")
def index():
    conn = db.get_db()
    profile = get_active_profile(conn)
    if profile is None:
        return redirect(url_for("create_profile"))
    return redirect(url_for("dashboard"))


@app.route("/create", methods=["GET", "POST"])
def create_profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        goal = request.form.get("goal")
        try:
            days_per_week = int(request.form.get("days_per_week", 3))
        except ValueError:
            days_per_week = 0
        experience_level = request.form.get("experience_level", "beginner")

        if not name or goal not in GOALS or days_per_week not in SPLITS:
            flash("נא למלא את כל השדות כראוי (שם, מטרה, ומספר ימי אימון תקין)", "error")
            return redirect(url_for("create_profile"))

        conn = db.get_db()
        profile_id = conn.insert_returning_id("profiles", {
            "name": name,
            "goal": goal,
            "experience_level": experience_level,
            "days_per_week": days_per_week,
            "created_at": db.now_iso(),
        })

        days = generate_program(conn, goal, days_per_week)
        save_program(conn, profile_id, goal, days)

        flash(f"התוכנית של {name} נוצרה בהצלחה!", "success")
        return redirect(url_for("dashboard"))

    return render_template("create.html", goals=GOALS)


# ---------- דשבורד + צ'ק-ליסט שבועי ----------

@app.route("/dashboard")
def dashboard():
    conn = db.get_db()
    profile = get_active_profile(conn)
    if profile is None:
        return redirect(url_for("create_profile"))

    program = get_active_program(conn, profile["id"])
    days = conn.execute(
        "SELECT * FROM program_days WHERE program_id = ? ORDER BY day_number",
        (program["id"],),
    ).fetchall()

    start, end = week_range()
    week_logs = conn.execute(
        """SELECT workout_logs.*, program_days.day_name
           FROM workout_logs
           JOIN program_days ON workout_logs.program_day_id = program_days.id
           WHERE workout_logs.profile_id = ? AND workout_date >= ? AND workout_date <= ?
           ORDER BY workout_date DESC""",
        (profile["id"], start.isoformat(), end.isoformat()),
    ).fetchall()

    report = compute_weekly_report(conn, profile["id"])

    return render_template(
        "dashboard.html",
        profile=profile,
        goal_info=GOALS[profile["goal"]],
        days=days,
        week_logs=week_logs,
        report=report,
        today=date.today().isoformat(),
    )


@app.route("/workout/<int:day_id>/complete", methods=["POST"])
def complete_workout(day_id):
    conn = db.get_db()
    profile = get_active_profile(conn)
    day = conn.execute("SELECT * FROM program_days WHERE id = ?", (day_id,)).fetchone()
    if profile is None or day is None:
        flash("לא ניתן לסמן את האימון", "error")
        return redirect(url_for("dashboard"))

    def _int_or_none(value):
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    conn.insert_returning_id("workout_logs", {
        "profile_id": profile["id"],
        "program_day_id": day_id,
        "workout_date": request.form.get("workout_date") or date.today().isoformat(),
        "avg_heart_rate": _int_or_none(request.form.get("avg_heart_rate")),
        "calories_burned": _int_or_none(request.form.get("calories_burned")),
        "note": request.form.get("note") or None,
        "created_at": db.now_iso(),
    })
    flash(f'"{day["day_name"]}" סומן כבוצע - כל הכבוד!', "success")
    return redirect(url_for("dashboard"))


@app.route("/workout/<int:log_id>/delete", methods=["POST"])
def delete_workout_log(log_id):
    conn = db.get_db()
    profile = get_active_profile(conn)
    conn.execute(
        "DELETE FROM workout_logs WHERE id = ? AND profile_id = ?",
        (log_id, profile["id"]),
    )
    conn.commit()
    flash("הרשומה נמחקה", "success")
    return redirect(url_for("dashboard"))


# ---------- התוכנית המלאה (צפייה ועריכה) ----------

@app.route("/program")
def view_program():
    conn = db.get_db()
    profile = get_active_profile(conn)
    if profile is None:
        return redirect(url_for("create_profile"))
    program = get_active_program(conn, profile["id"])

    days = conn.execute(
        "SELECT * FROM program_days WHERE program_id = ? ORDER BY day_number",
        (program["id"],),
    ).fetchall()

    days_data = []
    for day in days:
        exercises = conn.execute(
            """SELECT program_exercises.*, exercises.name AS exercise_name,
                      exercises.muscle_group, exercises.equipment
               FROM program_exercises
               JOIN exercises ON program_exercises.exercise_id = exercises.id
               WHERE day_id = ?
               ORDER BY order_index""",
            (day["id"],),
        ).fetchall()
        days_data.append({"day": day, "exercises": exercises})

    all_exercises = conn.execute("SELECT * FROM exercises ORDER BY muscle_group, name").fetchall()

    return render_template(
        "program.html",
        profile=profile,
        program=program,
        days_data=days_data,
        goal_info=GOALS[profile["goal"]],
        all_exercises=all_exercises,
    )


@app.route("/program/day/<int:day_id>/add", methods=["POST"])
def add_exercise(day_id):
    exercise_id = request.form.get("exercise_id")
    sets = request.form.get("sets", 3)
    reps = request.form.get("reps", "10-12")

    conn = db.get_db()
    day = conn.execute("SELECT * FROM program_days WHERE id = ?", (day_id,)).fetchone()
    if day is None or not exercise_id:
        flash("לא ניתן להוסיף את התרגיל", "error")
        return redirect(url_for("view_program"))

    max_row = conn.execute(
        "SELECT MAX(order_index) AS m FROM program_exercises WHERE day_id = ?", (day_id,)
    ).fetchone()
    next_order = (max_row["m"] + 1) if max_row["m"] is not None else 0

    conn.insert_returning_id("program_exercises", {
        "day_id": day_id,
        "exercise_id": exercise_id,
        "sets": sets,
        "reps": reps,
        "order_index": next_order,
    })
    flash("התרגיל נוסף בהצלחה", "success")
    return redirect(url_for("view_program"))


@app.route("/program/exercise/<int:pe_id>/delete", methods=["POST"])
def delete_exercise(pe_id):
    conn = db.get_db()
    conn.execute("DELETE FROM program_exercises WHERE id = ?", (pe_id,))
    conn.commit()
    flash("התרגיל הוסר מהתוכנית", "success")
    return redirect(url_for("view_program"))


# ---------- מעקב משקל ----------

@app.route("/weight", methods=["GET", "POST"])
def weight():
    conn = db.get_db()
    profile = get_active_profile(conn)
    if profile is None:
        return redirect(url_for("create_profile"))

    if request.method == "POST":
        try:
            weight_kg = float(request.form.get("weight_kg"))
        except (TypeError, ValueError):
            flash("נא להזין משקל תקין", "error")
            return redirect(url_for("weight"))

        conn.insert_returning_id("weight_logs", {
            "profile_id": profile["id"],
            "log_date": request.form.get("log_date") or date.today().isoformat(),
            "weight_kg": weight_kg,
            "note": request.form.get("note") or None,
            "created_at": db.now_iso(),
        })
        flash("המשקל נשמר", "success")
        return redirect(url_for("weight"))

    logs = conn.execute(
        "SELECT * FROM weight_logs WHERE profile_id = ? ORDER BY log_date DESC",
        (profile["id"],),
    ).fetchall()
    return render_template("weight.html", profile=profile, logs=logs, today=date.today().isoformat())


# ---------- צ'אט עם סוכן האימון ----------

@app.route("/chat", methods=["GET", "POST"])
def chat():
    conn = db.get_db()
    profile = get_active_profile(conn)
    if profile is None:
        return redirect(url_for("create_profile"))

    if request.method == "POST":
        user_message = request.form.get("message", "").strip()
        if not user_message:
            return redirect(url_for("chat"))

        if not coach.is_configured():
            flash("הצ'אט עדיין לא מוגדר - צריך להוסיף מפתח ANTHROPIC_API_KEY בהגדרות השרת.", "error")
            return redirect(url_for("chat"))

        conn.insert_returning_id("chat_messages", {
            "profile_id": profile["id"], "role": "user", "content": user_message, "created_at": db.now_iso(),
        })

        history_rows = conn.execute(
            "SELECT role, content FROM chat_messages WHERE profile_id = ? ORDER BY id DESC LIMIT 20",
            (profile["id"],),
        ).fetchall()
        history = [{"role": r["role"], "content": r["content"]} for r in reversed(history_rows)][:-1]

        report = compute_weekly_report(conn, profile["id"])
        recent_weights = conn.execute(
            "SELECT * FROM weight_logs WHERE profile_id = ? ORDER BY log_date DESC LIMIT 5",
            (profile["id"],),
        ).fetchall()

        try:
            reply = coach.get_reply(profile, report, recent_weights, history, user_message)
        except Exception as exc:  # noqa: BLE001 - רוצים להציג כל שגיאה בצ'אט במקום לקרוס
            reply = f"משהו השתבש בפנייה ל-Claude API: {exc}"

        conn.insert_returning_id("chat_messages", {
            "profile_id": profile["id"], "role": "assistant", "content": reply, "created_at": db.now_iso(),
        })
        return redirect(url_for("chat"))

    messages = conn.execute(
        "SELECT * FROM chat_messages WHERE profile_id = ? ORDER BY id",
        (profile["id"],),
    ).fetchall()
    return render_template("chat.html", profile=profile, messages=messages, configured=coach.is_configured())


# ---------- API לדוח השבועי (לשימוש המשימה המתוזמנת שמייצרת את המייל) ----------

@app.route("/api/weekly-report")
def api_weekly_report():
    token = request.args.get("token", "")
    expected = os.environ.get("REPORT_API_TOKEN")
    if not expected or token != expected:
        abort(403)

    conn = db.get_db()
    profile = get_active_profile(conn)
    if profile is None:
        return jsonify({"error": "no profile yet"}), 404

    report = compute_weekly_report(conn, profile["id"])
    return jsonify(report)


# מאתחל וזורע את מסד הנתונים אוטומטית בכל עלייה של האפליקציה - גם בהרצה מקומית
# (python app.py) וגם כש-gunicorn מרים אותה בפריסה. ה-SQL משתמש ב-IF NOT EXISTS,
# אז אפשר להריץ את זה שוב ושוב בלי נזק.
with app.app_context():
    try:
        db.init_db()
        seed_exercises()
    except Exception as exc:  # noqa: BLE001
        print(f"אזהרה: אתחול מסד הנתונים בהרצה נכשל ({exc}) - ייתכן שצריך להריץ flask --app app init-db ידנית")


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5050)
