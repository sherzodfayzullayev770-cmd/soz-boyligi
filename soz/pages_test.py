"""Test rejimi: daraja oshgani sari savollar qiyinlashadi."""

from __future__ import annotations

import time

import streamlit as st

from .config import *
from .data import *
from .db import *
from .ui import *


def level_plan(level: int) -> dict:
    """Har bir daraja uchun qiyinlik sozlamalari."""
    if level <= 2:
        return {"write_share": 0.0, "limit": 0, "hint": True}
    if level == 3:
        return {"write_share": 0.3, "limit": 0, "hint": False}
    if level == 4:
        return {"write_share": 0.5, "limit": 15, "hint": False}
    return {"write_share": 0.65, "limit": 10, "hint": False}


def build_options(word: dict, words: list[dict], level: int) -> list[str]:
    """Chalg'ituvchilar: pastda oson, yuqorida yaqin ma'noli."""
    others = list(dict.fromkeys(w["w"] for w in words if w["w"] != word["w"]))
    if level <= 1:
        others.sort(key=lambda option: abs(len(option) - len(word["w"])), reverse=True)
        picked = others[:3]
    elif level == 2:
        same = [w["w"] for w in words if w["topic"] == word["topic"] and w["w"] != word["w"]]
        picked = list(dict.fromkeys(shuffle(same) + shuffle(others)))[:3]
    else:
        near = [w["w"] for w in words if similar(w["w"], word["w"])]
        same = [w["w"] for w in words if w["topic"] == word["topic"] and w["w"] != word["w"]]
        picked = list(dict.fromkeys(shuffle(near) + shuffle(same) + shuffle(others)))[:3]
    return shuffle(picked + [word["w"]])


def build_test(words: list[dict], level: int) -> list[dict]:
    """Darajaga mos savollar: qiyin so'zlar, yozish savollari va vaqt chegarasi."""
    plan = level_plan(level)
    size = min(TEST_LEN + (2 if level >= 4 else 0), len(words))
    picked = pick_words(words, size, level)
    write_count = round(len(picked) * plan["write_share"])
    kinds = shuffle(["write"] * write_count + ["choice"] * (len(picked) - write_count))
    out = []
    for word, kind in zip(picked, kinds):
        limit = plan["limit"] * 2 if kind == "write" else plan["limit"]
        out.append(
            {
                **word,
                "kind": kind,
                "hint": plan["hint"],
                "limit": limit,
                "options": build_options(word, words, level) if kind == "choice" else [],
            }
        )
    return out


def timer(deadline: float, limit: int, lang: str, question: dict) -> None:
    """Vaqt chegarasi: vaqt tugasa javob xato hisoblanadi."""

    @st.fragment(run_every=1.0)
    def tick() -> None:
        left = int(round(deadline - time.time()))
        if left <= 0:
            st.session_state.test_result = ("timeout", "")
            st.session_state.goal_hit = record(lang, question, False, 0)
            st.rerun(scope="app")
            return
        st.markdown(
            '<div class="row"><b>⏱ Vaqt</b>'
            f'<span class="muted" style="margin:0;">{left} s</span></div>'
            + bar(left / limit * 100, "linear-gradient(90deg,#f59e0b,#ef4444)"),
            unsafe_allow_html=True,
        )

    tick()


def show_result(question: dict, result: tuple[str, str]) -> None:
    status, given = result
    if status == "ok":
        st.markdown('<div class="msg ok">✅ To\'g\'ri! +10 ball</div>', unsafe_allow_html=True)
        return
    if status == "empty":
        st.markdown('<div class="msg info">Iltimos, javob yozing 🙂</div>', unsafe_allow_html=True)
        return
    if status == "timeout":
        head = "⏱ Vaqt tugadi."
    else:
        head = f"❌ Xato: «{html_escape(given)}» emas." if given else "❌ Xato."
    st.markdown(
        f'<div class="msg no">{head} To\'g\'ri javob: <b>{html_escape(question["w"])}</b>'
        f' — {html_escape(question["uz"])}</div>',
        unsafe_allow_html=True,
    )


def page_test(lang: str, topic: str) -> None:
    words = pool(lang, topic)
    if len(words) < 4:
        st.info("Test uchun kamida 4 ta so'z kerak. Boshqa mavzuni tanlang.")
        return

    level = level_index(profile()["stars"])
    level_name = LEVEL_NAMES[level]
    deck_key = f"{lang}|{topic}"
    if st.session_state.get("test_key") != deck_key:
        st.session_state.test_key = deck_key
        st.session_state.test_qs = build_test(words, level)
        st.session_state.test_i = 0
        st.session_state.test_score = 0
        st.session_state.test_result = None
        st.session_state.test_done = False
        st.session_state.test_start = {}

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
              <div class="muted" style="font-size:12.5px;">Daraja: {html_escape(level_name)}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        if c1.button("🔁 Yana o'ynash", use_container_width=True, type="primary", key="test_again"):
            st.session_state.test_qs = build_test(words, level_index(profile()["stars"]))
            st.session_state.test_i = 0
            st.session_state.test_score = 0
            st.session_state.test_result = None
            st.session_state.test_done = False
            st.session_state.test_start = {}
            st.rerun()
        if c2.button("🏠 Asosiy", use_container_width=True, key="test_home"):
            st.session_state.page = "home"
            st.rerun()
        return

    question = questions[index]
    result = st.session_state.test_result

    st.markdown(
        f'<div class="row"><b>✅ Test</b><span class="muted" style="margin:0;">'
        f"{index + 1} / {len(questions)} · ⭐ {st.session_state.test_score * 10}"
        f" · {html_escape(level_name)}</span></div>"
        + bar(index / len(questions) * 100),
        unsafe_allow_html=True,
    )

    if question["limit"] and result is None:
        starts = dict(st.session_state.get("test_start") or {})
        if index not in starts:
            starts[index] = time.time()
            st.session_state.test_start = starts
        deadline = starts[index] + question["limit"]
        if time.time() >= deadline:
            st.session_state.test_result = ("timeout", "")
            st.session_state.goal_hit = record(lang, question, False, 0)
            st.rerun()
        timer(deadline, question["limit"], lang, question)

    rtl = " rtl" if LANGS[lang]["rtl"] else ""
    if question["kind"] == "write":
        hint = '<div class="word-sub">Chet tilida yozing</div>' if question["hint"] else ""
        st.markdown(
            f"""<div class="wordbox">
              {hint}
              <div class="word" style="font-size:29px;">{html_escape(question['uz'])}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        if question["hint"]:
            st.markdown(
                f'<div class="muted" style="font-size:12.5px;text-align:center;">'
                f"{html_escape(LANGS[lang]['name'])}</div>",
                unsafe_allow_html=True,
            )
    else:
        hint = '<div class="word-sub">Tarjimasini tanlang</div>' if question["hint"] else ""
        st.markdown(
            f"""<div class="wordbox">
              {hint}
              <div class="word{rtl}">{html_escape(question['w'])}</div>
            </div>""",
            unsafe_allow_html=True,
        )

    if question["kind"] == "choice":
        for row in range(0, len(question["options"]), 2):
            cols = st.columns(2)
            for column, i in zip(cols, range(row, min(row + 2, len(question["options"])))):
                option = question["options"][i]
                label = option
                if result is not None:
                    if option == question["w"]:
                        label = f"✅ {option}"
                    elif result[1] == option:
                        label = f"❌ {option}"
                with column:
                    if st.button(
                        label,
                        use_container_width=True,
                        key=f"test_opt_{index}_{i}",
                        disabled=result is not None,
                        type="primary" if result is not None and option == question["w"] else "secondary",
                    ):
                        correct = option == question["w"]
                        st.session_state.test_result = ("ok" if correct else "no", option)
                        if correct:
                            st.session_state.test_score += 1
                        st.session_state.goal_hit = record(lang, question, correct, 10 if correct else 0)
                        st.rerun()
    elif result is None:
        with st.form(key=f"test_form_{index}", clear_on_submit=False):
            answer = st.text_input(
                "Javobingiz",
                key=f"test_write_{index}",
                placeholder="Javobni yozing...",
            )
            submitted = st.form_submit_button(
                "Tekshirish", use_container_width=True, type="primary"
            )
        if submitted:
            typed = norm(answer)
            if not typed:
                st.session_state.test_result = ("empty", "")
            elif typed in accepted(question["w"]):
                st.session_state.test_result = ("ok", answer)
                st.session_state.test_score += 1
                st.session_state.goal_hit = record(lang, question, True, 10)
            else:
                st.session_state.test_result = ("no", answer)
                st.session_state.goal_hit = record(lang, question, False, 0)
            st.rerun()
    elif result[0] != "empty":
        st.markdown(
            f'<div class="card"><div class="row"><b>{html_escape(question["uz"])}</b>'
            f'<span class="muted" style="margin:0;">{html_escape(question["topic"])}</span></div>'
            f'<div class="answer{rtl}" style="font-size:22px;">{html_escape(question["w"])}</div></div>',
            unsafe_allow_html=True,
        )

    if result is not None:
        show_result(question, result)
        last = index + 1 >= len(questions)
        label = "🏁 Natijani ko'rish" if last else "➡️ Keyingi savol"
        if result[0] == "empty":
            if st.button("↩️ Qayta yozish", use_container_width=True, key="test_retry"):
                st.session_state.test_result = None
                st.rerun()
        elif st.button(label, use_container_width=True, type="primary", key="test_next"):
            st.session_state.test_i += 1
            st.session_state.test_result = None
            if st.session_state.test_i >= len(st.session_state.test_qs):
                st.session_state.test_done = True
            st.rerun()
