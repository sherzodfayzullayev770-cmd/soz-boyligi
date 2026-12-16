"""Test rejimi."""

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


def page_test(lang: str, topic: str) -> None:
    words = pool(lang, topic)
    if len(words) < 4:
        st.info("Test uchun kamida 4 ta so'z kerak. Boshqa mavzuni tanlang.")
        return

    deck_key = f"{lang}|{topic}"
    if st.session_state.get("test_key") != deck_key:
        st.session_state.test_key = deck_key
        st.session_state.test_qs = build_test(words)
        st.session_state.test_i = 0
        st.session_state.test_score = 0
        st.session_state.test_choice = None
        st.session_state.test_done = False

    questions = st.session_state.test_qs
    index = st.session_state.test_i

    if st.session_state.test_done:
        score = st.session_state.test_score
        total = len(questions)
        percent = score / total * 100 if total else 0
        emoji = "🏆" if percent == 100 else "🌟" if percent >= 70 else "💪"
        title = "Mukammal natija!" if percent == 100 else "Yaxshi!" if percent >= 70 else "Yana urinib ko'ring!"
        st.markdown(
            f"""<div class="wordbox">
              <div style="font-size:46px;">{emoji}</div>
              <div class="word" style="font-size:23px;margin-top:6px;">{title}</div>
              <div class="answer" style="font-size:30px;">{score} / {total}</div>
              <div class="muted" style="font-size:13.5px;">To'g'ri javoblar: {percent:.0f}%</div>
              {bar(percent)}
            </div>""",
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        if c1.button("🔁 Yana o'ynash", use_container_width=True, type="primary", key="test_again"):
            st.session_state.test_qs = build_test(words)
            st.session_state.test_i = 0
            st.session_state.test_score = 0
            st.session_state.test_choice = None
            st.session_state.test_done = False
            st.rerun()
        if c2.button("🏠 Asosiy", use_container_width=True, key="test_home"):
            st.session_state.page = "home"
            st.rerun()
        return

    question = questions[index]
    st.markdown(
        f'<div class="row"><b>✅ Test</b><span class="muted" style="margin:0;">'
        f"{index + 1} / {len(questions)} · ⭐ {st.session_state.test_score * 10}</span></div>"
        + bar(index / len(questions) * 100),
        unsafe_allow_html=True,
    )

    rtl = " rtl" if LANGS[lang]["rtl"] else ""
    st.markdown(
        f"""<div class="wordbox">
          <div class="word-sub">Tarjimasini tanlang</div>
          <div class="word{rtl}">{html_escape(question['w'])}</div>
        </div>""",
        unsafe_allow_html=True,
    )

    choice = st.session_state.test_choice
    for row in range(0, len(question["options"]), 2):
        cols = st.columns(2)
        for column, i in zip(cols, range(row, min(row + 2, len(question["options"])))):
            option = question["options"][i]
            label = option
            if choice is not None:
                if option == question["w"]:
                    label = f"✅ {option}"
                elif option == choice:
                    label = f"❌ {option}"
            with column:
                if st.button(
                    label,
                    use_container_width=True,
                    key=f"test_opt_{index}_{i}",
                    disabled=choice is not None,
                    type="primary" if choice is not None and option == question["w"] else "secondary",
                ):
                    st.session_state.test_choice = option
                    correct = option == question["w"]
                    if correct:
                        st.session_state.test_score += 1
                    st.session_state.goal_hit = record(lang, question, correct, 10 if correct else 0)
                    st.rerun()

    if choice is not None:
        correct = choice == question["w"]
        if correct:
            st.markdown(
                '<div class="msg ok">✅ To\'g\'ri! +10 ball</div>', unsafe_allow_html=True
            )
        else:
            st.markdown(
                f'<div class="msg no">❌ Xato. To\'g\'ri javob: <b>{html_escape(question["w"])}</b>'
                f' — {html_escape(question["uz"])}</div>',
                unsafe_allow_html=True,
            )
        last = index + 1 >= len(questions)
        if st.button("🏁 Natijani ko'rish" if last else "➡️ Keyingi savol",
                     use_container_width=True, type="primary", key="test_next"):
            st.session_state.test_i += 1
            st.session_state.test_choice = None
            if st.session_state.test_i >= len(questions):
                st.session_state.test_done = True
            st.rerun()


def build_test(words: list[dict]) -> list[dict]:
    picked = shuffle(words)[: min(TEST_LEN, len(words))]
    out = []
    for word in picked:
        others = [w["w"] for w in words if w["w"] != word["w"]]
        options = shuffle(others)[:3] + [word["w"]]
        out.append({**word, "options": shuffle(options)})
    return out
