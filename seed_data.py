# -*- coding: utf-8 -*-
"""
seed_data.py
------------
"הידע הביתי" של האפליקציה: המטרות האפשריות, ספריית התרגילים, וחלוקות האימונים (splits).
"""

GOALS = {
    "muscle_gain": {"label": "עלייה במסת שריר (היפרטרופיה)", "sets": 4, "reps": "8-12", "rest": "60-90 שניות"},
    "fat_loss": {"label": "ירידה באחוזי שומן", "sets": 3, "reps": "12-15", "rest": "30-45 שניות"},
    "strength": {"label": "כוח מקסימלי", "sets": 5, "reps": "3-6", "rest": "2-3 דקות"},
    "endurance": {"label": "סיבולת שרירית", "sets": 3, "reps": "15-20", "rest": "30 שניות"},
    "general_fitness": {"label": "כושר גופני כללי ובריאות", "sets": 3, "reps": "10-12", "rest": "45-60 שניות"},
}

EXERCISES = [
    {"name": "סקוואט עם מוט", "muscle_group": "רגליים", "equipment": "מוט ומשקולות", "goal_tags": "all"},
    {"name": "לחיצת רגליים במכונה", "muscle_group": "רגליים", "equipment": "מכונה", "goal_tags": "all"},
    {"name": "לאנג'ים הליכה", "muscle_group": "רגליים", "equipment": "משקולות יד", "goal_tags": "all"},
    {"name": "פשיטת ברך במכונה", "muscle_group": "רגליים", "equipment": "מכונה", "goal_tags": "all"},

    {"name": "לחיצת חזה עם מוט", "muscle_group": "חזה", "equipment": "מוט ומשקולות", "goal_tags": "all"},
    {"name": "לחיצת חזה בשיפוע עם משקולות יד", "muscle_group": "חזה", "equipment": "משקולות יד", "goal_tags": "all"},
    {"name": "פרפר (Fly) בכבלים", "muscle_group": "חזה", "equipment": "כבלים", "goal_tags": "all"},
    {"name": "שכיבות סמיכה", "muscle_group": "חזה", "equipment": "משקל גוף", "goal_tags": "all"},

    {"name": "משיכת מוט לחתירה", "muscle_group": "גב", "equipment": "מוט ומשקולות", "goal_tags": "all"},
    {"name": "פולי עליון", "muscle_group": "גב", "equipment": "מכונה", "goal_tags": "all"},
    {"name": "דדליפט רומני", "muscle_group": "גב", "equipment": "מוט ומשקולות", "goal_tags": "all"},
    {"name": "פנול לגב עליון (Face Pull)", "muscle_group": "גב", "equipment": "כבלים", "goal_tags": "all"},

    {"name": "לחיצת כתפיים עם משקולות יד", "muscle_group": "כתפיים", "equipment": "משקולות יד", "goal_tags": "all"},
    {"name": "הרחקת כתפיים לצד (Lateral Raise)", "muscle_group": "כתפיים", "equipment": "משקולות יד", "goal_tags": "all"},
    {"name": "חתירה זקופה", "muscle_group": "כתפיים", "equipment": "מוט ומשקולות", "goal_tags": "all"},

    {"name": "כפיפת מרפק עם מוט (Bicep Curl)", "muscle_group": "ידיים", "equipment": "מוט", "goal_tags": "all"},
    {"name": "פשיטת מרפק בכבל (Triceps Pushdown)", "muscle_group": "ידיים", "equipment": "כבלים", "goal_tags": "all"},
    {"name": "כפיפת פטיש (Hammer Curl)", "muscle_group": "ידיים", "equipment": "משקולות יד", "goal_tags": "all"},

    {"name": "פלאנק", "muscle_group": "ליבה", "equipment": "משקל גוף", "goal_tags": "all"},
    {"name": "כפיפות בטן", "muscle_group": "ליבה", "equipment": "משקל גוף", "goal_tags": "all"},
    {"name": "הרמת רגליים תלויה", "muscle_group": "ליבה", "equipment": "מתקן מתח", "goal_tags": "all"},
    {"name": "Russian Twist", "muscle_group": "ליבה", "equipment": "משקולת/כדור", "goal_tags": "all"},

    {"name": "הליכון - הליכה מהירה בשיפוע", "muscle_group": "קרדיו", "equipment": "הליכון", "goal_tags": "fat_loss,endurance,general_fitness"},
    {"name": "חבל קפיצה - אינטרוולים", "muscle_group": "קרדיו", "equipment": "חבל קפיצה", "goal_tags": "fat_loss,endurance"},
    {"name": "אופניים נייחות", "muscle_group": "קרדיו", "equipment": "אופני כושר", "goal_tags": "fat_loss,endurance,general_fitness"},
]

SPLITS = {
    3: [
        {"day_name": "יום A - גוף מלא", "groups": ["רגליים", "חזה", "גב", "ליבה"]},
        {"day_name": "יום B - גוף מלא", "groups": ["רגליים", "גב", "כתפיים", "ידיים"]},
        {"day_name": "יום C - גוף מלא", "groups": ["חזה", "גב", "רגליים", "ליבה"]},
    ],
    4: [
        {"day_name": "יום A - פלג גוף עליון", "groups": ["חזה", "גב", "כתפיים", "ידיים"]},
        {"day_name": "יום B - פלג גוף תחתון + ליבה", "groups": ["רגליים", "ליבה"]},
        {"day_name": "יום C - פלג גוף עליון", "groups": ["חזה", "גב", "כתפיים", "ידיים"]},
        {"day_name": "יום D - פלג גוף תחתון + ליבה", "groups": ["רגליים", "ליבה"]},
    ],
    5: [
        {"day_name": "יום A - חזה", "groups": ["חזה"]},
        {"day_name": "יום B - גב", "groups": ["גב"]},
        {"day_name": "יום C - רגליים", "groups": ["רגליים"]},
        {"day_name": "יום D - כתפיים וידיים", "groups": ["כתפיים", "ידיים"]},
        {"day_name": "יום E - ליבה וקרדיו", "groups": ["ליבה"]},
    ],
}
