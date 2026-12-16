"""Doimiy qiymatlar, yo'llar va baza sxemasi."""

from __future__ import annotations

import json
import os
import random
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

BASE = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("SOZ_BOY_DB") or BASE / "soz_boyligi.db")
WORDS_DIR = BASE / "words"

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
