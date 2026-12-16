"""Asosiy sahifa va kartochkalar."""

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


def page_home(lang: str, topic: str) -> None:
    p = profile()
    done, goal = studied_today()
    level_no, level_name, level_pct = level_of(p["stars"])
    percent = done / goal * 100 if goal else 0
    left = max(0, goal - done)
    name = (p.get("name") or "").strip()
    hello = f"Salom, {name}!" if name else "Salom, do'stim!"

    st.markdown(
        f"""<div class="hero">
          <div class="hero-top">
            <span class="hero-logo">🎈</span>
            <div>
              <div class="hero-title">{html_escape(hello)}</div>
              <div class="hero-sub">Har kuni ozgina — bir oyda 300 ta so'z!</div>
            </div>
          </div>
          <div class="chips">
            <span class="chip">🔥 {p['streak']} kun</span>
            <span class="chip">⭐ {p['stars']} ball</span>
            <span class="chip">🏅 {level_no}-daraja</span>
          </div>
        </div>""",
        unsafe_allow_html=True,
    )

    goal_html = (
        '<div class="row"><b>🎯 Bugungi maqsad</b>'
        f"<span><b>{done}/{goal}</b></span></div>"
        + bar(percent)
        + (
            f'<div class="muted">Maqsad bajarildi! Zo\'r ish 👏</div>'
            if left == 0
            else f'<div class="muted">Yana {left} ta so\'z qoldi. Boshlaymizmi? 💪</div>'
        )
    )
    card_open(goal_html)

    c1, c2 = st.columns(2)
    if c1.button("🃏 Kartochkalar", use_container_width=True, type="primary", key="home_cards"):
        st.session_state.page = "cards"
        st.rerun()
    if c2.button("✅ Test", use_container_width=True, key="home_test"):
        st.session_state.page = "test"
        st.rerun()
    c3, c4 = st.columns(2)
    if c3.button("⌨️ So'z yozish", use_container_width=True, key="home_write"):
        st.session_state.page = "write"
        st.rerun()
    if c4.button("📊 Hisobot", use_container_width=True, key="home_stats"):
        st.session_state.page = "stats"
        st.rerun()

    words = pool(lang, topic)
    if words:
        wotd = words[date.today().toordinal() % len(words)]
        st.markdown(
            f"""<div class="card">
              <div class="row"><b>✨ Kun so'zi</b><span class="pill">{html_escape(wotd['topic'])}</span></div>
              <div class="word {'rtl' if LANGS[lang]['rtl'] else ''}" style="font-size:28px;margin-top:10px;">
                {html_escape(wotd['w'])}
              </div>
              <div class="answer" style="font-size:19px;margin-top:6px;">{html_escape(wotd['uz'])}</div>
            </div>""",
            unsafe_allow_html=True,
        )

    card_open(
        f'<div class="row"><b>🏅 {level_no}-daraja · {level_name}</b>'
        f'<span class="muted" style="margin:0;">{p["stars"] % LEVEL_STEP}/{LEVEL_STEP}</span></div>'
        + bar(level_pct, "linear-gradient(90deg,#8b5cf6,#22c1e8)")
        + '<div class="muted">Keyingi darajaga ball yig\'ing.</div>'
    )
    st.markdown(
        '<div class="foot">So\'z boyligi · o\'zbek tilida o\'rganing 🇺🇿</div>',
        unsafe_allow_html=True,
    )


def page_cards(lang: str, topic: str) -> None:
    words = pool(lang, topic)
    if not words:
        st.info("Bu mavzuda so'z topilmadi.")
        return

    deck_key = f"{lang}|{topic}"
    if st.session_state.get("card_key") != deck_key:
        st.session_state.card_key = deck_key
        st.session_state.card_deck = shuffle(words)[:CARD_DECK]
        st.session_state.card_i = 0
        st.session_state.card_rev = False
        st.session_state.card_known = 0
        st.session_state.card_told = False

    deck = st.session_state.card_deck
    index = st.session_state.card_i

    if index >= len(deck):
        known = st.session_state.card_known
        percent = known / len(deck) * 100 if deck else 0
        st.markdown('<div class="wordbox"><div style="font-size:44px;">🎉</div>'
                    '<div class="word" style="font-size:24px;margin-top:8px;">To\'plam tugadi!</div>'
                    f'<div class="muted" style="font-size:14px;">Bilgan so\'zlaringiz: <b>{known} / {len(deck)}</b></div>'
                    + bar(percent) + "</div>", unsafe_allow_html=True)
        if st.button("🔁 Yangi to'plam", use_container_width=True, type="primary", key="cards_again"):
            st.session_state.card_deck = shuffle(words)[:CARD_DECK]
            st.session_state.card_i = 0
            st.session_state.card_rev = False
            st.session_state.card_known = 0
            st.rerun()
        return

    word = deck[index]
    rtl = " rtl" if LANGS[lang]["rtl"] else ""
    st.markdown(
        f'<div class="row"><b>🃏 Kartochkalar</b><span class="muted" style="margin:0;">{index + 1} / {len(deck)}</span></div>'
        + bar((index / len(deck)) * 100),
        unsafe_allow_html=True,
    )

    answer_html = (
        f'<div class="answer">{html_escape(word["uz"])}</div>' if st.session_state.card_rev else ""
    )
    st.markdown(
        f'<div class="wordbox">'
        f'<div class="word-sub">{html_escape(word["topic"])}</div>'
        f'<div class="word{rtl}">{html_escape(word["w"])}</div>'
        f"{answer_html}"
        f"</div>",
        unsafe_allow_html=True,
    )

    if not st.session_state.card_rev:
        if st.button("👀 Javobni ko'rish", use_container_width=True, type="primary", key="cards_reveal"):
            st.session_state.card_rev = True
            st.rerun()
    else:
        c1, c2 = st.columns(2)
        if c1.button("❌ Bilmadim", use_container_width=True, key="cards_no"):
            record(lang, word, False, 0)
            st.session_state.card_i += 1
            st.session_state.card_rev = False
            st.rerun()
        if c2.button("✅ Bilaman", use_container_width=True, type="primary", key="cards_yes"):
            record(lang, word, True, 3)
            st.session_state.card_i += 1
            st.session_state.card_known += 1
            st.session_state.card_rev = False
            st.rerun()

    fav = is_fav(lang, word)
    label = "💛 Sevimlilardan olib tashlash" if fav else "🤍 Sevimlilarga qo'shish"
    if st.button(label, use_container_width=True, key=f"cards_fav_{index}"):
        toggle_fav(lang, word)
        st.rerun()
