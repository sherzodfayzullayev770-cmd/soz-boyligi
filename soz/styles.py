"""CSS uslublari: matn `style.css` va `style2.css` fayllarida."""

from pathlib import Path

HERE = Path(__file__).resolve().parent

CSS = "".join(
    (HERE / name).read_text(encoding="utf-8")
    for name in ("style.css", "style2.css")
)
