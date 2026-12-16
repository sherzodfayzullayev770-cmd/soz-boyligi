# So'z boyligi

Chet tili so'zlarini yodlash uchun Duolingo uslubidagi o'yin. Ilova Python va
Streamlit'da yozilgan, interfeys to'liq o'zbek tilida.

## Imkoniyatlar

- 6 til: ingliz, rus, turk, nemis, ispan, arab (arabchada o'ngdan chapga yozuv).
- Har bir tilda 13 mavzu va 138 so'z, o'zbekcha tarjima bilan.
- 5 mashq: kartochkalar, 4 variantli test, tarjimani yozish, sevimli so'zlar, hisobot.
- Kunlik seriya, ball, daraja, o'zlashtirilgan foiz va kunlik maqsad (10 so'z).
- Qiyinlik darajasi ball bilan oshadi: pastda oson so'zlar va 4 variantli test;
  yuqorida qiyin so'zlar, yaqin ma'noli chalg'ituvchilar, kamroq ko'rsatma,
  yozish savollari va vaqt chegarasi (10-20 soniya).
- Natijalar SQLite bazasida saqlanadi. Profil yoki parol kerak emas.

## Qanday ishga tushirish

1. Python 3.10 yoki yangiroq versiyani o'rnating.
2. Kutubxonani o'rnating:

```bash
pip install -r requirements.txt
```

3. Ilovani ishga tushiring:

```bash
streamlit run streamlit_app.py
```

Brauzerda `http://localhost:8501` manzili ochiladi.

## Streamlit Cloud

1. [share.streamlit.io](https://share.streamlit.io) saytiga kiring.
2. **New app** tugmasini bosing.
3. Repo: `sherzodfayzullayev770-cmd/soz-boyligi`, branch: `main`,
   main file path: `streamlit_app.py`.
4. **Deploy** tugmasini bosing.

## Fayllar

- `streamlit_app.py` — kirish nuqtasi: sozlamalar va asosiy oqim.
- `soz/` — ilova kodi: ma'lumotlar, baza, sahifalar va CSS.
- `words/*.json` — so'zlar bazasi: `en`, `ru`, `tr`, `de`, `es`, `ar`.
- `requirements.txt` — kerakli kutubxona.
- `soz_boyligi.db` — ilova birinchi ishga tushganda o'zi yaratiladi.

---

SHERZOD FAYZULLAYEV CREATED
