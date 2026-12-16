"""SQLite bazasi bilan ishlash."""

from __future__ import annotations

import json
import os
import random
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

from .config import *
from .data import *


@st.cache_resource
def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("INSERT OR IGNORE INTO profile(id) VALUES (1)")
    conn.commit()
    return conn


def profile() -> dict:
    row = db().execute("SELECT * FROM profile WHERE id = 1").fetchone()
    data = dict(row)
    data.setdefault("daily_goal", DAILY_DEFAULT)
    if not data.get("daily_goal"):
        data["daily_goal"] = DAILY_DEFAULT
    return data


def progress_map(lang: str) -> dict:
    rows = db().execute("SELECT * FROM progress WHERE lang = ?", (lang,)).fetchall()
    return {row["uid"]: dict(row) for row in rows}


def record(lang: str, word: dict, correct: bool, stars: int) -> bool:
    """Javobni saqlaydi. Kunlik maqsad shu javob bilan bajarilgan bo'lsa True qaytaradi."""
    conn = db()
    uid = uid_of(lang, word)
    now = date.today().isoformat()
    row = conn.execute(
        "SELECT correct, wrong FROM progress WHERE uid = ?", (uid,)
    ).fetchone()
    if row:
        right = row["correct"] + (1 if correct else 0)
        wrong = row["wrong"] + (0 if correct else 1)
        learned = 1 if (right >= 3 and right >= wrong) else 0
        conn.execute(
            "UPDATE progress SET correct = ?, wrong = ?, learned = ?, updated = ? WHERE uid = ?",
            (right, wrong, learned, now, uid),
        )
    else:
        right = 1 if correct else 0
        wrong = 0 if correct else 1
        conn.execute(
            "INSERT INTO progress(uid, lang, topic, correct, wrong, learned, fav, updated)"
            " VALUES (?, ?, ?, ?, ?, 0, 0, ?)",
            (uid, lang, word["topic"], right, wrong, now),
        )

    p = profile()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    if p["last_day"] == now:
        streak = p["streak"]
        done = p["done_today"]
    elif p["last_day"] == yesterday:
        streak = p["streak"] + 1
        done = 0
    else:
        streak = 1
        done = 0
    done += 1
    goal = int(p["daily_goal"] or DAILY_DEFAULT)
    conn.execute(
        "UPDATE profile SET stars = ?, streak = ?, best_streak = ?, last_day = ?,"
        " done_today = ?, today = ? WHERE id = 1",
        (
            p["stars"] + max(0, int(stars)),
            streak,
            max(p["best_streak"], streak),
            now,
            done,
            now,
        ),
    )
    conn.commit()
    return done == goal


def toggle_fav(lang: str, word: dict) -> None:
    conn = db()
    uid = uid_of(lang, word)
    row = conn.execute("SELECT fav FROM progress WHERE uid = ?", (uid,)).fetchone()
    if row:
        conn.execute("UPDATE progress SET fav = ? WHERE uid = ?", (0 if row["fav"] else 1, uid))
    else:
        conn.execute(
            "INSERT INTO progress(uid, lang, topic, fav, updated) VALUES (?, ?, ?, 1, ?)",
            (uid, lang, word["topic"], date.today().isoformat()),
        )
    conn.commit()


def is_fav(lang: str, word: dict) -> bool:
    row = db().execute(
        "SELECT fav FROM progress WHERE uid = ?", (uid_of(lang, word),)
    ).fetchone()
    return bool(row and row["fav"])


def reset_all() -> None:
    conn = db()
    conn.execute("DELETE FROM progress")
    conn.execute(
        "UPDATE profile SET stars = 0, streak = 0, best_streak = 0, last_day = '',"
        " done_today = 0, today = '' WHERE id = 1"
    )
    conn.commit()
