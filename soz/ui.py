"""Kichik UI yordamchilari."""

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
from .db import *

# Yordamchilar
# --------------------------------------------------------------------------- #
def level_of(stars: int) -> tuple[int, str, float]:
    index = min(stars // LEVEL_STEP, len(LEVEL_NAMES) - 1)
    into = stars % LEVEL_STEP
    percent = 100.0 if index == len(LEVEL_NAMES) - 1 else into / LEVEL_STEP * 100
    return index + 1, LEVEL_NAMES[index], percent


def level_index(stars: int) -> int:
    """Ball bo'yicha daraja raqami: 0 (eng past) dan 5 (eng yuqori) gacha."""
    return min(max(0, int(stars)) // LEVEL_STEP, len(LEVEL_NAMES) - 1)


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


# --------------------------------------------------------------------------- #
# CSS
# --------------------------------------------------------------------------- #
