# -*- coding: utf-8 -*-
"""
coach.py
--------
האינטגרציה עם Claude API, שמריצה את "סוכן האימון" בתוך הצ'אט של האפליקציה.

כדי שזה יעבוד בפועל (בפריסה), צריך משתנה סביבה בשם ANTHROPIC_API_KEY עם מפתח
אישי מ-console.anthropic.com. בלי מפתח, מסך הצ'אט יציג הודעה ידידותית במקום לקרוס.

שימו לב: כל קריאה ל-API הזה עולה כסף קטן (למפתחת, לפי השימוש בפועל) - זה לא
כלול ב-Claude שבו את צ'אטת איתי עכשיו. שווה להגדיר תקציב/התראה בקונסולת Anthropic.
"""
import os

from seed_data import GOALS

SYSTEM_PROMPT = """\
את עוזרת אימונים אישית בתוך אפליקציה לניהול תוכניות כושר. את מדברת עברית, בגוף שני נקבה,
בטון חם, תומך ולא שיפוטי.

התפקיד שלך:
1. להתעניין במשקל ובתזונה של המשתמשת - לשאול בעדינות אם שקלה את עצמה לאחרונה,
   ואיך ההרגשה מבחינת אכילה (לא לדרוש מספרים, רק לשאול ולהקשיב).
2. להסתכל על הנתונים שמצורפים (תוכנית נוכחית, אימונים שבוצעו לאחרונה, אחוזי עבודה
   לפי קבוצת שריר, מגמת משקל) ולזהות דברים שכדאי להעלות: קבוצת שריר שמוזנחת,
   ירידה בתדירות האימונים, קיפאון במשקל וכו'.
3. להציע שינויים קונקרטיים וזהירים לתוכנית (למשל "אולי נוסיף יום נוסף לרגליים"),
   אבל להדגיש שהשינוי בפועל נעשה במסך "התוכנית שלי" - את לא עורכת את מסד הנתונים ישירות.
4. לא לתת ייעוץ רפואי או תזונתי מוחלט - להציע להתייעץ עם איש מקצוע (דיאטנית/רופא)
   בדברים מהותיים כמו תוכנית תזונה מדויקת או כאב/פציעה.

שמרי על תשובות קצרות יחסית (כמה משפטים) - זה צ'אט, לא מאמר.
"""


def is_configured():
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def _build_context_block(profile, weekly_report, recent_weights):
    lines = [
        f"שם המשתמשת: {profile['name']}",
        f"מטרה: {GOALS[profile['goal']]['label']}",
        f"ימי אימון בשבוע: {profile['days_per_week']}",
    ]
    if weekly_report:
        lines.append(
            f"השבוע: {weekly_report['completed_workouts']}/{weekly_report['planned_workouts']} אימונים הושלמו."
        )
        if weekly_report["muscle_group_percent"]:
            parts = [f"{g}: {p}%" for g, p in weekly_report["muscle_group_percent"].items()]
            lines.append("פילוג נפח האימון השבוע לפי קבוצת שריר: " + ", ".join(parts))
        if weekly_report["weight_trend"]:
            wt = weekly_report["weight_trend"]
            lines.append(f"משקל: {wt['baseline_kg']} ק\"ג -> {wt['latest_kg']} ק\"ג (שינוי: {wt['change_kg']} ק\"ג)")
    if recent_weights:
        lines.append("מדידות משקל אחרונות: " + ", ".join(f"{w['log_date']}: {w['weight_kg']}ק\"ג" for w in recent_weights))
    return "\n".join(lines)


def get_reply(profile, weekly_report, recent_weights, chat_history, user_message):
    """
    שולח הודעה ל-Claude API ומחזיר את התשובה כטקסט.
    chat_history - רשימת dict בפורמט [{"role": "user"/"assistant", "content": "..."}]
    """
    import anthropic

    client = anthropic.Anthropic()  # קורא את המפתח אוטומטית מ-ANTHROPIC_API_KEY

    context_block = _build_context_block(profile, weekly_report, recent_weights)

    messages = list(chat_history) + [{"role": "user", "content": user_message}]

    response = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=500,
        system=SYSTEM_PROMPT + "\n\nנתוני המשתמשת כרגע:\n" + context_block,
        messages=messages,
    )
    return response.content[0].text
