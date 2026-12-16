"""So'zlar bazasini o'qish va normallashtirish."""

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


# Qiyinlik
# --------------------------------------------------------------------------- #
def similar(a: str, b: str) -> bool:
    """Ikki so'z yozilishi yaqinmi (bir xil boshlanish yoki juda o'xshash uzunlik)."""
    na, nb = norm(a), norm(b)
    if not na or not nb or na == nb:
        return False
    if na[:2] == nb[:2]:
        return True
    short, long_ = sorted((len(na), len(nb)))
    return long_ - short <= 1 and na[:1] == nb[:1]


def hard_score(word: dict, words: list[dict]) -> float:
    """So'zning taxminiy qiyinligi: uzunlik + o'xshash so'zlar soni."""
    close = sum(1 for w in words if similar(word["w"], w["w"]))
    return len(norm(word["w"])) + close * 1.5


def pick_words(words: list[dict], size: int, level: int) -> list[dict]:
    """Darajaga mos so'zlar: pastki darajada oson, yuqori darajada qiyin."""
    size = min(size, len(words))
    ordered = sorted(words, key=lambda w: hard_score(w, words))
    if level <= 1:
        head = ordered[: max(size * 2, len(ordered) // 2)]
        return random.sample(head, min(size, len(head)))
    if level >= 4:
        tail = ordered[len(ordered) // 2:]
        return random.sample(tail, min(size, len(tail)))
    return random.sample(words, size)


# --------------------------------------------------------------------------- #
