import json
import os
import streamlit as st

st.set_page_config(page_title="Эко-трекер школы", page_icon="🌿", layout="centered")

# ---------- Настройки ----------
ФАЙЛ_ДАННЫХ = "eco_data.json"

КЛАССЫ = [f"{номер}{буква}" for номер in range(1, 10) for буква in ["А", "Б", "В", "Г", "Д"]]
КЛАССЫ += [f"{номер}{буква}" for номер in [10, 11] for буква in ["А", "Б"]]

ТИПЫ = {
    "Макулатура (за кг)": 2,
    "Батарейки (за штуку)": 5,
    "Субботник (за участие)": 10,
}

ЧЕЛЛЕНДЖИ = {
    "Килограмм добра": {"тип": "Макулатура (за кг)", "цель": 5, "единица": "кг"},
    "Сотня батареек": {"тип": "Батарейки (за штуку)", "цель": 100, "единица": "шт."},
    "Чистый двор": {"тип": "Субботник (за участие)", "цель": 3, "единица": "участ."},
}

# ---------- Загрузка и сохранение данных ----------
def загрузить():
    if not os.path.exists(ФАЙЛ_ДАННЫХ):
        return {"records": [], "challenges": {имя: True for имя in ЧЕЛЛЕНДЖИ}}
    try:
        with open(ФАЙЛ_ДАННЫХ, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = {}
    if not isinstance(data, dict):
        data = {}
    if not isinstance(data.get("records"), list):
        data["records"] = []
    чел = data.get("challenges")
    if not isinstance(чел, dict):
        чел = {}
    for имя in ЧЕЛЛЕНДЖИ:
        if not isinstance(чел.get(имя), bool):
            чел[имя] = True
    data["challenges"] = чел
    return data

def сохранить(data):
    with open(ФАЙЛ_ДАННЫХ, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ---------- Подсчёты ----------
def totals(data):
    t = {кл: 0 for кл in КЛАССЫ}
    for rec in data["records"]:
        кл = rec.get("класс")
        if кл in t:
            t[кл] += rec.get("баллы", 0)
    return t

def сдано_классом(data, тип, класс):
    количество = 0
    for rec in data["records"]:
        if rec.get("класс") == класс and rec.get("тип") == тип:
            количество += rec.get("количество", 0)
    return количество

# ---------- Интерфейс ----------
st.title("🌿 Эко-трекер школы")
st.caption("Прототип: сдача вторсырья, рейтинг классов и челленджи")

data = загрузить()
сохранить(data)  # дозаписываем недостающие поля, если их не было

# --- Сайдбар: управление ---
with st.sidebar:
    st.header("⚙️ Управление")
    st.subheader("Челленджи")
    for имя in ЧЕЛЛЕНДЖИ:
        data["challenges"][имя] = st.checkbox(имя, value=data["challenges"][имя], key=f"cb_{имя}")
    st.divider()
    st.subheader("Опасная зона")
    if st.checkbox("Я точно хочу всё стереть", key="confirm_reset"):
        if st.button("🗑️ Сбросить все данные", type="primary"):
            data = {"records": [], "challenges": {имя: True for имя in ЧЕЛЛЕНДЖИ}}
            сохранить(data)
            st.success("Данные сброшены!")
            st.rerun()

# --- Форма сдачи ---
st.header("📥 Форма сдачи вторсырья")
with st.form("сдача", clear_on_submit=True):
    класс = st.selectbox("Класс", КЛАССЫ)
    тип = st.selectbox("Что сдаём", list(ТИПЫ.keys()))
    количество = st.number_input("Количество", min_value=0.0, step=1.0)
    сдано = st.form_submit_button("Принять сдачу ✅")

if сдано:
    if количество <= 0:
        st.error("Количество должно быть больше нуля!")
    elif тип == "Батарейки (за штуку)" and количество != int(количество):
        st.error("Батарейки считаются целыми штуками — введите целое число.")
    else:
        количество = int(количество) if float(количество).is_integer() else количество
        баллы = ТИПЫ[тип] * количество
        запись = {
            "дата": __import__("datetime").datetime.now().strftime("%d.%m.%Y %H:%M"),
            "класс": класс,
            "тип": тип,
            "количество": количество,
            "баллы": баллы,
        }
        data["records"].append(запись)
        сохранить(data)
        st.success(f"Принято! Класс {класс} получает {баллы} баллов 🎉")

# --- Рейтинг ---
st.header("🏆 Рейтинг классов")
итоги = totals(data)
активные = {кл: б for кл, б in итоги.items() if б > 0}
if активные:
    медали = ["🥇", "🥈", "🥉"]
    for i, (кл, б) in enumerate(sorted(активные.items(), key=lambda x: -x[1])):
        значок = медали[i] if i < 3 else "▫️"
        st.markdown(f"**{значок} {кл}** — {б} балл(ов)")
else:
    st.info("Пока никто не сдавал — будьте первыми!")

# --- Челленджи ---
st.header("🎯 Челленджи")
for имя, чел in ЧЕЛЛЕНДЖИ.items():
    if not data["challenges"][имя]:
        st.markdown(f"**{имя}** — 🔒 *Неактивен. Челлендж ещё не запущен.*")
        continue
    st.subheader(имя)
    завершены = []
    for кл in КЛАССЫ:
        сдано_этим = сдано_классом(data, чел["тип"], кл)
        if сдано_этим >= чел["цель"]:
            завершены.append(кл)
    if завершены:
        st.markdown("Завершён ✅ у классов: " + ", ".join(завершены))
    топ = sorted(
        ((кл, сдано_классом(data, чел["тип"], кл)) for кл in КЛАССЫ),
        key=lambda x: -x[1],
    )
    показаны = 0
    for кл, сдано_этим in топ:
        if сдано_этим == 0 or показаны >= 5:
            break
        st.markdown(f"**{кл}** — {сдано_этим} из {чел['цель']} {чел['единица']}")
        st.progress(min(сдано_этим / чел["цель"], 1.0))
        показаны += 1
    if показаны == 0:
        st.info("Пока никто не начал — сдайте первым!")

# --- История ---
st.header("📜 История начислений")
фильтр = st.selectbox("Показать все классы или один", ["Все классы"] + КЛАССЫ)
записи = data["records"]
if фильтр != "Все классы":
    записи = [r for r in записи if r.get("класс") == фильтр]
if записи:
    for rec in reversed(записи[-30:]):
        st.markdown(
            f"`{rec.get('дата', '—')}` **{rec.get('класс', '—')}** — "
            f"{rec.get('тип', '—')}: {rec.get('количество', 0)} → "
            f"**+{rec.get('баллы', 0)} баллов**"
        )
else:
    st.info("Записей пока нет.")
