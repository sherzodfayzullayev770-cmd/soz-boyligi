"""So'z boyligi — chet tili so'zlarini yodlash o'yini.

Ishga tushirish:  streamlit run streamlit_app.py
"""

from __future__ import annotations

import json
import os
import random
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

BASE = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("SOZ_BOY_DB") or BASE / "soz_boyligi.db")
WORDS_DIR = BASE / "words"

st.set_page_config(
    page_title="So'z boyligi",
    page_icon="🎈",
    layout="centered",
    initial_sidebar_state="collapsed",
)

TOPIC_ALL = "Barcha mavzular"
LANG_ORDER = ["en", "ru", "tr", "de", "es", "ar"]
LEVEL_STEP = 150
LEVEL_NAMES = [
    "Yangi boshlovchi",
    "Izlanuvchi",
    "Bilimdon",
    "Til ustasi",
    "So'z qahramoni",
    "Til afsonasi",
]
CARD_DECK = 20
TEST_LEN = 10
WRITE_LEN = 10
DAILY_DEFAULT = 10

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT DEFAULT '',
    stars INTEGER DEFAULT 0,
    streak INTEGER DEFAULT 0,
    best_streak INTEGER DEFAULT 0,
    last_day TEXT DEFAULT '',
    done_today INTEGER DEFAULT 0,
    today TEXT DEFAULT '',
    daily_goal INTEGER DEFAULT 10
);
CREATE TABLE IF NOT EXISTS progress (
    uid TEXT PRIMARY KEY,
    lang TEXT NOT NULL,
    topic TEXT NOT NULL,
    correct INTEGER DEFAULT 0,
    wrong INTEGER DEFAULT 0,
    learned INTEGER DEFAULT 0,
    fav INTEGER DEFAULT 0,
    updated TEXT DEFAULT ''
);
"""


# --------------------------------------------------------------------------- #
# Ma'lumotlar
# --------------------------------------------------------------------------- #
@st.cache_data
def load_langs() -> dict:
    langs: dict = {}
    for path in sorted(WORDS_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        words, topics = [], []
        for topic in data["topics"]:
            topics.append(topic["name"])
            for uz, foreign in topic["words"]:
                words.append({"uz": uz, "w": foreign, "topic": topic["name"]})
        langs[data["code"]] = {
            "code": data["code"],
            "name": data["name"],
            "flag": data["flag"],
            "rtl": bool(data.get("rtl", False)),
            "topics": topics,
            "words": words,
        }
    order = {code: i for i, code in enumerate(LANG_ORDER)}
    return dict(sorted(langs.items(), key=lambda item: order.get(item[0], 99)))


LANGS = load_langs()
LANG_CODES = list(LANGS)


def norm(text: str) -> str:
    """Katta-kichik harf, ortiqcha bo'shliq va tinish belgilariga bag'rikeng qilish."""
    text = str(text).strip().lower()
    text = re.sub(r"[\u064B-\u0652\u0670]", "", text)  # arabcha harakatlar
    text = re.sub(r"[¿?¡!.,;:'\"()\[\]…«»]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def accepted(word: str) -> set[str]:
    """To'g'ri javob sifatida qabul qilinadigan variantlar."""
    base = norm(word)
    variants = {base}
    for prefix in ("to ", "the ", "der ", "die ", "das ", "el ", "la ", "los ", "las "):
        if base.startswith(prefix):
            variants.add(base[len(prefix):])
    variants.discard("")
    return variants


def pool(lang: str, topic: str) -> list[dict]:
    words = LANGS[lang]["words"]
    return [w for w in words if topic == TOPIC_ALL or w["topic"] == topic]


def uid_of(lang: str, word: dict) -> str:
    return f"{lang}:{word['uz']}"


# --------------------------------------------------------------------------- #
# Baza
# --------------------------------------------------------------------------- #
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


# --------------------------------------------------------------------------- #
# Yordamchilar
# --------------------------------------------------------------------------- #
def level_of(stars: int) -> tuple[int, str, float]:
    index = min(stars // LEVEL_STEP, len(LEVEL_NAMES) - 1)
    into = stars % LEVEL_STEP
    percent = 100.0 if index == len(LEVEL_NAMES) - 1 else into / LEVEL_STEP * 100
    return index + 1, LEVEL_NAMES[index], percent


def studied_today() -> tuple[int, int]:
    p = profile()
    done = p["done_today"] if p["today"] == date.today().isoformat() else 0
    return done, int(p["daily_goal"] or DAILY_DEFAULT)


def bar(percent: float, colour: str = "") -> str:
    style = f"background:{colour};" if colour else ""
    return (
        f'<div class="bar"><div class="fill" style="width:{max(0.0, min(100.0, percent)):.1f}%;{style}"></div></div>'
    )


def card_open(html: str) -> None:
    st.markdown(f'<div class="card">{html}</div>', unsafe_allow_html=True)


def html_escape(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def shuffle(items: list) -> list:
    out = list(items)
    random.shuffle(out)
    return out


def fresh_deck(key: str, words: list[dict], size: int) -> None:
    st.session_state[key] = shuffle(words)[:size]
