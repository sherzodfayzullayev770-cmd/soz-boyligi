"""Yozish rejimi."""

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

def page_write(lang: str, topic: str) -> None:
    words = pool(lang, topic)
    if not words:
        st.info("Bu mavzuda so'z topilmadi.")
        return

    level = level_index(profile()["stars"])
    size = WRITE_LEN - 2 if level <= 1 else WRITE_LEN + 4 if level >= 4 else WRITE_LEN
    deck_key = f"{lang}|{topic}"
    if st.session_state.get("write_key") != deck_key:
        st.session_state.write_key = deck_key
        st.session_state.write_qs = pick_words(words, min(size, len(words)), level)
        st.session_state.write_i = 0
        st.session_state.write_score = 0
        st.session_state.write_state = None
        st.session_state.write_done = False

    questions = st.session_state.write_qs
    index = st.session_state.write_i

    if st.session_state.write_done:
        score = st.session_state.write_score
        total = len(questions)
        percent = score / total * 100 if total else 0
        st.markdown(
            f"""<div class="wordbox">
              <div style="font-size:44px;">✍️</div>
              <div class="word" style="font-size:23px;margin-top:6px;">Yozish tugadi!</div>
              <div class="answer" style="font-size:30px;">{score} / {total}</div>
              {bar(percent)}
              <div class="muted" style="font-size:13.5px;">Aniqlik: {percent:.0f}%</div>
            </div>""",
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        if c1.button("🔁 Yana yozish", use_container_width=True, type="primary", key="write_again"):
            st.session_state.write_qs = pick_words(words, min(size, len(words)), level)
            st.session_state.write_i = 0
            st.session_state.write_score = 0
            st.session_state.write_state = None
            st.session_state.write_done = False
            st.rerun()
        if c2.button("🏠 Asosiy", use_container_width=True, key="write_home"):
            st.session_state.page = "home"
            st.rerun()
        return

    question = questions[index]
    st.markdown(
        f'<div class="row"><b>⌨️ So\'zni yozish</b><span class="muted" style="margin:0;">'
        f"{index + 1} / {len(questions)} · ⭐ {st.session_state.write_score * 5}</span></div>"
        + bar(index / len(questions) * 100),
        unsafe_allow_html=True,
    )
    state = st.session_state.write_state
    if state is None:
        hint_html = (
            '<div class="word-sub">Tarjima qiling</div>' if level <= 3 else ""
        )
        lang_html = (
            f'<div class="muted" style="font-size:12.5px;">{html_escape(LANGS[lang]["name"])}</div>'
            if level <= 2
            else ""
        )
        st.markdown(
            f"""<div class="wordbox">
              {hint_html}
              <div class="word" style="font-size:29px;">{html_escape(question['uz'])}</div>
              {lang_html}
            </div>""",
            unsafe_allow_html=True,
        )

    if state is None:
        with st.form(key=f"write_form_{index}", clear_on_submit=False):
            answer = st.text_input("Javobingiz", key=f"write_input_{index}",
                                   placeholder="Javobni yozing...")
            submitted = st.form_submit_button("Tekshirish", use_container_width=True, type="primary")
        if submitted:
            typed = norm(answer)
            if not typed:
                st.session_state.write_state = ("empty", answer)
            elif typed in accepted(question["w"]):
                st.session_state.write_state = ("ok", answer)
                st.session_state.write_score += 1
                st.session_state.goal_hit = record(lang, question, True, 5)
            else:
                st.session_state.write_state = ("no", answer)
                st.session_state.goal_hit = record(lang, question, False, 0)
            st.rerun()
    else:
        status, given = state
        if status == "ok":
            st.markdown('<div class="msg ok">✅ To\'g\'ri! +5 ball</div>', unsafe_allow_html=True)
        elif status == "no":
            st.markdown(
                f'<div class="msg no">❌ Xato: «{html_escape(given)}» emas.'
                f' To\'g\'ri javob: <b>{html_escape(question["w"])}</b></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown('<div class="msg info">Iltimos, javob yozing 🙂</div>', unsafe_allow_html=True)

        st.markdown(
            f'<div class="card"><div class="row"><b>{html_escape(question["uz"])}</b>'
            f'<span class="muted" style="margin:0;">{html_escape(question["topic"])}</span></div>'
            f'<div class="answer" style="font-size:22px;">{html_escape(question["w"])}</div></div>',
            unsafe_allow_html=True,
        )
        if status == "empty":
            if st.button("↩️ Qayta yozish", use_container_width=True, key="write_retry"):
                st.session_state.write_state = None
                st.rerun()
        else:
            if st.button("➡️ Keyingi so'z", use_container_width=True, type="primary", key="write_next"):
                st.session_state.write_state = None
                st.session_state.write_i += 1
                if st.session_state.write_i >= len(questions):
                    st.session_state.write_done = True
                st.rerun()


