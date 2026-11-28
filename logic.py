# -*- coding: utf-8 -*-
"""
logic.py
--------
המוח של האפליקציה: יצירת תוכנית אימונים אוטומטית, ובהמשך הקובץ - חישוב
"תמונת המצב השבועית" (כמה אחוז מהנפח השבועי הושקע בכל קבוצת שריר, כמה
אימונים הושלמו, דופק ממוצע, קלוריות, ומגמת משקל).
"""
from datetime import timedelta, date

import db as dbmod
from seed_data import GOALS, SPLITS


# ---------- יצירת תוכנית ----------

def _filter_by_goal(rows, goal):
    return [r for r in rows if r["goal_tags"] == "all" or goal in r["goal_tags"].split(",")]


def _pick_unique(rows, count, offset):
    n = len(rows)
    if n == 0:
        return []
    count = min(count, n)
    return [rows[(offset + i) % n] for i in range(count)]


def _distribute_counts(num_groups, total=6):
    base = total // num_groups
    extra = total % num_groups
    return [base + (1 if i < extra else 0) for i in range(num_groups)]


def generate_program(db, goal, days_per_week):
    goal_info = GOALS[goal]
    split = SPLITS[days_per_week]

    all_exercises = db.execute("SELECT * FROM exercises").fetchall()

    days = []
    for day_index, day_def in enumerate(split):
        groups = day_def["groups"]
        counts = _distribute_counts(len(groups), total=6)

        day_exercises = []
        for group, count in zip(groups, counts):
            group_rows = [r for r in all_exercises if r["muscle_group"] == group]
            candidates = _filter_by_goal(group_rows, goal)
            picks = _pick_unique(candidates, count, offset=day_index)
            for ex in picks:
                day_exercises.append({
                    "exercise_id": ex["id"],
                    "name": ex["name"],
                    "muscle_group": ex["muscle_group"],
                    "sets": goal_info["sets"],
                    "reps": goal_info["reps"],
                })

        if goal in ("fat_loss", "endurance"):
            cardio_rows = [r for r in all_exercises if r["muscle_group"] == "קרדיו"]
            cardio_candidates = _filter_by_goal(cardio_rows, goal)
            cardio_pick = _pick_unique(cardio_candidates, 1, offset=day_index)
            for ex in cardio_pick:
                day_exercises.append({
                    "exercise_id": ex["id"],
                    "name": ex["name"],
                    "muscle_group": ex["muscle_group"],
                    "sets": 1,
                    "reps": "15-20 דקות",
                })

        days.append({
            "day_number": day_index + 1,
            "day_name": day_def["day_name"],
            "exercises": day_exercises,
        })

    return days


def save_program(db, profile_id, goal, days):
    program_id = db.insert_returning_id("programs", {
        "profile_id": profile_id,
        "goal": goal,
        "created_at": dbmod.now_iso(),
    })

    for day in days:
        day_id = db.insert_returning_id("program_days", {
            "program_id": program_id,
            "day_number": day["day_number"],
            "day_name": day["day_name"],
        })

        for order_index, ex in enumerate(day["exercises"]):
            db.insert_returning_id("program_exercises", {
                "day_id": day_id,
                "exercise_id": ex["exercise_id"],
                "sets": ex["sets"],
                "reps": ex["reps"],
                "order_index": order_index,
            })

    return program_id


# ---------- תמונת מצב שבועית ----------

def week_range(reference_date=None):
    """
    מחזיר (תחילת שבוע, סוף שבוע) כאשר השבוע מתחיל ביום ראשון (כמקובל בישראל).
    reference_date - אובייקט date; אם לא מועבר, נלקח התאריך של היום.
    """
    if reference_date is None:
        reference_date = date.today()
    # Python: Monday=0 ... Sunday=6. רוצים ראשון=0: (weekday+1) % 7
    days_since_sunday = (reference_date.weekday() + 1) % 7
    start = reference_date - timedelta(days=days_since_sunday)
    end = start + timedelta(days=6)
    return start, end


def compute_weekly_report(db, profile_id, reference_date=None):
    """
    בונה את תמונת המצב השבועית של פרופיל נתון:
    - אחוז נפח אימון (סטים) לכל קבוצת שריר, מתוך הימים שסומנו כ"בוצע" השבוע
    - כמות אימונים שהושלמו מול המתוכנן באותו שבוע
    - דופק ממוצע וסך קלוריות שנשרפו (אם הוזנו)
    - שינוי במשקל מתחילת השבוע (אם יש נתוני משקל)
    """
    start, end = week_range(reference_date)
    start_s, end_s = start.isoformat(), end.isoformat()

    profile = db.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
    if profile is None:
        return None

    logs = db.execute(
        """SELECT * FROM workout_logs
           WHERE profile_id = ? AND workout_date >= ? AND workout_date <= ?
           ORDER BY workout_date""",
        (profile_id, start_s, end_s),
    ).fetchall()

    muscle_group_sets = {}
    total_sets = 0
    heart_rates = []
    calories_total = 0

    for log in logs:
        exercises = db.execute(
            """SELECT program_exercises.sets, exercises.muscle_group
               FROM program_exercises
               JOIN exercises ON program_exercises.exercise_id = exercises.id
               WHERE program_exercises.day_id = ?""",
            (log["program_day_id"],),
        ).fetchall()
        for ex in exercises:
            muscle_group_sets[ex["muscle_group"]] = muscle_group_sets.get(ex["muscle_group"], 0) + ex["sets"]
            total_sets += ex["sets"]

        if log["avg_heart_rate"]:
            heart_rates.append(log["avg_heart_rate"])
        if log["calories_burned"]:
            calories_total += log["calories_burned"]

    muscle_group_percent = {}
    if total_sets > 0:
        for group, sets in muscle_group_sets.items():
            muscle_group_percent[group] = round(100 * sets / total_sets, 1)

    # כמה ימי אימון "אמורים" להיות באותו שבוע, לפי התוכנית הפעילה
    program = db.execute(
        "SELECT * FROM programs WHERE profile_id = ? ORDER BY id DESC LIMIT 1",
        (profile_id,),
    ).fetchone()
    planned_days = profile["days_per_week"]

    # מגמת משקל: המדידה האחרונה מול המדידה הכי קרובה לפני תחילת השבוע
    weight_rows = db.execute(
        "SELECT * FROM weight_logs WHERE profile_id = ? ORDER BY log_date",
        (profile_id,),
    ).fetchall()
    weight_trend = None
    if weight_rows:
        latest = weight_rows[-1]
        before_week = [w for w in weight_rows if w["log_date"] < start_s]
        baseline = before_week[-1] if before_week else weight_rows[0]
        weight_trend = {
            "latest_kg": latest["weight_kg"],
            "latest_date": latest["log_date"],
            "baseline_kg": baseline["weight_kg"],
            "baseline_date": baseline["log_date"],
            "change_kg": round(latest["weight_kg"] - baseline["weight_kg"], 1),
        }

    return {
        "profile_name": profile["name"],
        "week_start": start_s,
        "week_end": end_s,
        "completed_workouts": len(logs),
        "planned_workouts": planned_days,
        "muscle_group_percent": muscle_group_percent,
        "avg_heart_rate": round(sum(heart_rates) / len(heart_rates)) if heart_rates else None,
        "total_calories": calories_total or None,
        "weight_trend": weight_trend,
    }
