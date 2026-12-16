"""Sevimli so'zlar va hisobot."""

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
from .ui import *


def page_fav(lang: str, topic: str) -> None:
    rows = db().execute(
        "SELECT uid, topic, fav FROM progress WHERE lang = ? AND fav = 1 ORDER BY updated DESC",
        (lang,),
    ).fetchall()
    by_uid = {uid_of(lang, w): w for w in LANGS[lang]["words"]}
    items = [(by_uid[row["uid"]], row["topic"]) for row in rows if row["uid"] in by_uid]

    st.markdown(
        f'<div class="row"><b>⭐ Sevimli so\'zlar</b>'
        f'<span class="pill">{LANGS[lang]["flag"]} {len(items)} ta</span></div>',
        unsafe_allow_html=True,
    )
    if not items:
        st.markdown(
            '<div class="card"><div class="muted" style="margin:0;font-size:13.5px;">'
            "Hozircha sevimli so'z yo'q. Kartochkalarda 🤍 tugmasini bosing va so'zlar shu yerda yig'iladi."
            "</div></div>",
            unsafe_allow_html=True,
        )
        return

    rtl = " rtl" if LANGS[lang]["rtl"] else ""
    for word, word_topic in items:
        left, right = st.columns([4, 1], vertical_alignment="center")
        with left:
            st.markdown(
                f'<div class="favrow{rtl}"><div><div class="w">{html_escape(word["w"])}</div>'
                f'<div class="u">{html_escape(word["uz"])} · {html_escape(word_topic)}</div></div></div>',
                unsafe_allow_html=True,
            )
        with right:
            if st.button("🗑️", key=f"fav_del_{uid_of(lang, word)}", use_container_width=True):
                toggle_fav(lang, word)
                st.rerun()


def page_stats(lang: str, topic: str) -> None:
    p = profile()
    words = pool(lang, TOPIC_ALL)
    prog = progress_map(lang)
    learned = sum(1 for w in words if prog.get(uid_of(lang, w), {}).get("learned"))
    studied = sum(1 for w in words if uid_of(lang, w) in prog)
    percent = learned / len(words) * 100 if words else 0
    done, goal = studied_today()
    level_no, level_name, level_pct = level_of(p["stars"])

    st.markdown(
        f"""<div class="grid2">
          <div class="stat green"><div class="num">🔥 {p['streak']}</div><div class="lab">Kunlik seriya</div></div>
          <div class="stat purple"><div class="num">⭐ {p['stars']}</div><div class="lab">Umumiy ball</div></div>
          <div class="stat blue"><div class="num">🏅 {level_no}</div><div class="lab">{level_name}</div></div>
          <div class="stat pink"><div class="num">📚 {studied}</div><div class="lab">O'rganilgan so'z</div></div>
        </div>""",
        unsafe_allow_html=True,
    )

    card_open(
        f'<div class="row"><b>📈 O\'zlashtirish</b><span>{learned} / {len(words)}</span></div>'
        + bar(percent)
        + f'<div class="muted">So\'z boyligingiz: {percent:.0f}% o\'zlashtirildi '
          f'({LANGS[lang]["name"]}).</div>'
    )
    card_open(
        f'<div class="row"><b>🎯 Bugungi maqsad</b><span>{done} / {goal}</span></div>'
        + bar(done / goal * 100 if goal else 0)
        + '<div class="muted">Maqsadni o\'zgartirsangiz, tizim shu songa qarab hisoblaydi.</div>'
    )
    new_goal = st.number_input(
        "Kunlik maqsad (so'z soni)", min_value=3, max_value=50, value=int(goal), step=1,
        key="goal_input",
    )
    if st.button("🎯 Maqsadni saqlash", use_container_width=True, key="goal_save"):
        db().execute("UPDATE profile SET daily_goal = ? WHERE id = 1", (int(new_goal),))
        db().commit()
        st.success(f"Kunlik maqsad: {int(new_goal)} so'z")
        st.rerun()

    card_open(
        f'<div class="row"><b>🏅 Keyingi daraja</b><span>{p["stars"] % LEVEL_STEP}/{LEVEL_STEP}</span></div>'
        + bar(level_pct, "linear-gradient(90deg,#8b5cf6,#22c1e8)")
        + f'<div class="muted">Har {LEVEL_STEP} ball — yangi daraja.</div>'
    )

    st.markdown('<div class="row" style="margin-top:6px;"><b>📚 Mavzular bo\'yicha</b></div>',
                unsafe_allow_html=True)
    for name in LANGS[lang]["topics"]:
        topic_words = [w for w in words if w["topic"] == name]
        topic_learned = sum(1 for w in topic_words if prog.get(uid_of(lang, w), {}).get("learned"))
        value = topic_learned / len(topic_words) * 100 if topic_words else 0
        st.markdown(
            f'<div style="margin:10px 0 2px;">'
            f'<div class="row"><span style="font-size:13.5px;font-weight:700;">{html_escape(name)}</span>'
            f'<span class="muted" style="margin:0;">{topic_learned}/{len(topic_words)}</span></div>'
            + bar(value) + "</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    name_value = st.text_input("Ismingiz (ixtiyoriy)", value=p.get("name") or "",
                               key="name_input", placeholder="Masalan: Sherzod")
    if st.button("💾 Ismni saqlash", use_container_width=True, key="name_save"):
        db().execute("UPDATE profile SET name = ? WHERE id = 1", (name_value.strip(),))
        db().commit()
        st.success("Saqlandi!")
        st.rerun()

    with st.expander("⚙️ Ma'lumotlarni boshqarish"):
        st.caption("Barcha ballar, seriya va so'z natijalari o'chadi.")
        if not st.session_state.get("confirm_reset"):
            if st.button("🗑️ Natijalarni tozalash", use_container_width=True, key="reset_start"):
                st.session_state.confirm_reset = True
                st.rerun()
        else:
            st.warning("Aniq o'chirasizmi?")
            c1, c2 = st.columns(2)
            if c1.button("Ha, o'chirish", use_container_width=True, type="primary", key="reset_yes"):
                reset_all()
                st.session_state.confirm_reset = False
                for key in ("card_key", "test_key", "write_key"):
                    st.session_state.pop(key, None)
                st.success("Tozalandi.")
                st.rerun()
            if c2.button("Bekor qilish", use_container_width=True, key="reset_no"):
                st.session_state.confirm_reset = False
                st.rerun()

    st.markdown(
        '<div class="foot">Natijalar SQLite bazasida saqlanadi (soz_boyligi.db).</div>',
        unsafe_allow_html=True,
    )
