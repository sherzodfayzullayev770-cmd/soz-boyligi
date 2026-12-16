"""So'z boyligi — chet tili so'zlarini yodlash o'yini.

Ishga tushirish:  streamlit run streamlit_app.py
"""

import streamlit as st

st.set_page_config(
    page_title="So'z boyligi",
    page_icon="🎈",
    layout="centered",
    initial_sidebar_state="collapsed",
)

from soz.config import *  # noqa: E402
from soz.data import *  # noqa: E402
from soz.db import *  # noqa: E402
from soz.ui import *  # noqa: E402
from soz.styles import CSS  # noqa: E402
from soz.pages_basic import page_home, page_cards  # noqa: E402
from soz.pages_test import page_test  # noqa: E402
from soz.pages_write import page_write  # noqa: E402
from soz.pages_progress import page_fav, page_stats  # noqa: E402


def main() -> None:
    st.markdown(CSS, unsafe_allow_html=True)

    if "page" not in st.session_state:
        st.session_state.page = "home"
    if "confirm_reset" not in st.session_state:
        st.session_state.confirm_reset = False

    if not LANG_CODES:
        st.error("words papkasida so'zlar topilmadi.")
        return

    lang = st.selectbox(
        "🌍 Tilni tanlang",
        LANG_CODES,
        format_func=lambda code: f"{LANGS[code]['flag']}  {LANGS[code]['name']}",
        key="lang_sel",
    )
    if st.session_state.get("prev_lang") != lang:
        st.session_state.prev_lang = lang
        st.session_state["topic_sel"] = TOPIC_ALL

    topic = st.selectbox(
        "📚 Mavzu",
        [TOPIC_ALL] + LANGS[lang]["topics"],
        key="topic_sel",
    )

    nav = [
        ("home", "🏠 Asosiy"),
        ("cards", "🃏 Karta"),
        ("test", "✅ Test"),
        ("write", "⌨️ Yozish"),
        ("fav", "⭐ Sevimli"),
        ("stats", "📊 Hisobot"),
    ]
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    for start in (0, 3):
        cols = st.columns(3)
        for column, (page_id, label) in zip(cols, nav[start:start + 3]):
            with column:
                if st.button(
                    label,
                    key=f"nav_{page_id}",
                    use_container_width=True,
                    type="primary" if st.session_state.page == page_id else "secondary",
                ):
                    st.session_state.page = page_id
                    st.rerun()

    hit = st.session_state.pop("goal_hit", False)
    if hit:
        st.markdown(
            '<div class="msg ok">🎉 Kunlik maqsad bajarildi! Zo\'r ish, davom eting!</div>',
            unsafe_allow_html=True,
        )

    page = st.session_state.page
    if page == "cards":
        page_cards(lang, topic)
    elif page == "test":
        page_test(lang, topic)
    elif page == "write":
        page_write(lang, topic)
    elif page == "fav":
        page_fav(lang, topic)
    elif page == "stats":
        page_stats(lang, topic)
    else:
        page_home(lang, topic)

    st.markdown(
        '<div class="credit">SHERZOD FAYZULLAYEV CREATED</div>',
        unsafe_allow_html=True,
    )



main()
