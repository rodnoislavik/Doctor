import asyncio
import logging
import re
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message, CallbackQuery, ReplyKeyboardRemove
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import matplotlib.pyplot as plt
import io
import database as db  # твоя база данных

# --- CONFIG ---
TOKEN = "8571250352:AAHSjoeS7JXDpmt_HDXU7Kpnzkk6lzI9ffA"
logging.basicConfig(level=logging.INFO)

bot = Bot(TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler()

TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")

# ---------------- KEYBOARDS ----------------
def kb_main():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🩺 Подсказки", callback_data="menu_tips"),
         InlineKeyboardButton(text="💊 Лекарства", callback_data="menu_meds")],
        [InlineKeyboardButton(text="⏰ Будильник", callback_data="menu_alarms"),
         InlineKeyboardButton(text="🚰 Вода", callback_data="menu_water")],
        [InlineKeyboardButton(text="📔 Симптомы", callback_data="menu_symptoms"),
         InlineKeyboardButton(text="📋 Задачи", callback_data="menu_tasks")],
        [InlineKeyboardButton(text="⚙️ Профиль", callback_data="menu_profile")]
    ])

def kb_back_main():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
    ])

# ---------------- START ----------------
@dp.message(Command("start"))
async def cmd_start(msg: Message):
    db.init_db()
    db.ensure_user(msg.from_user.id, msg.from_user.username)
    await msg.answer("👋 Привет! Я твой помощник по здоровью.", reply_markup=kb_main())

# ---------------- BACK ----------------
@dp.callback_query(F.data == "back_main")
async def back_main(cb: CallbackQuery):
    await cb.message.edit_text("Главное меню:", reply_markup=kb_main())
    await cb.answer()

# ---------------- TIPS ----------------
@dp.callback_query(F.data == "menu_tips")
async def menu_tips(cb: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🤒 Простуда", callback_data="tip_cold"),
         InlineKeyboardButton(text="🤧 Насморк", callback_data="tip_runny")],
        [InlineKeyboardButton(text="🤕 Головная боль", callback_data="tip_head"),
         InlineKeyboardButton(text="🌡️ Лихорадка", callback_data="tip_fever")],
        [InlineKeyboardButton(text="😴 Сонливость", callback_data="tip_sleepiness"),
         InlineKeyboardButton(text="😰 Тревога", callback_data="tip_anxiety")],
        [InlineKeyboardButton(text="🤢 Тошнота", callback_data="tip_nausea"),
         InlineKeyboardButton(text="💨 Кашель", callback_data="tip_cough")],
        [InlineKeyboardButton(text="🤮 Рвота", callback_data="tip_vomiting"),
         InlineKeyboardButton(text="💓 Сердцебиение", callback_data="tip_heart")],
        [InlineKeyboardButton(text="🦵 Боль в ногах", callback_data="tip_leg_pain"),
         InlineKeyboardButton(text="🖐️ Онемение рук", callback_data="tip_numb_hands")],
        [InlineKeyboardButton(text="🦷 Зубная боль", callback_data="tip_tooth")],
        [InlineKeyboardButton(text="👀 Сухость глаз", callback_data="tip_dry_eyes"),
         InlineKeyboardButton(text="👂 Боль в ушах", callback_data="tip_ear_pain")],
        [InlineKeyboardButton(text="🤧 Аллергия", callback_data="tip_allergy"),
         InlineKeyboardButton(text="🩹 Порез", callback_data="tip_cut")],
        [InlineKeyboardButton(text="🤕 Ушиб", callback_data="tip_bruise"),
         InlineKeyboardButton(text="🦶 Боль в стопах", callback_data="tip_foot_pain")],
        [InlineKeyboardButton(text="🤒 Грипп", callback_data="tip_flu"),
         InlineKeyboardButton(text="😤 Заложенность носа", callback_data="tip_nasal_congestion")],
        [InlineKeyboardButton(text="🤯 Стресс", callback_data="tip_stress"),
         InlineKeyboardButton(text="🥵 Жар", callback_data="tip_heat")],
        [InlineKeyboardButton(text="❄️ Озноб", callback_data="tip_chills"),
         InlineKeyboardButton(text="💧 Обезвоживание", callback_data="tip_dehydration")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
    ])
    await cb.message.edit_text("Выбери состояние:", reply_markup=kb)
    await cb.answer()

@dp.callback_query(F.data.startswith("tip_"))
async def tips(cb: CallbackQuery):
    mapping = {
        "tip_cold": "Тёплый чай, отдых, много жидкости.",
        "tip_runny": "Промывание носа, увлажнение воздуха, больше воды.",
        "tip_head": "Отдохни в темном помещении, при необходимости — обезболивающее.",
        "tip_fever": "Пей воду, отдыхай, при высокой температуре используйте жаропонижающее.",
        "tip_sleepiness": "Попробуй поспать, избегай кофеина, проветривание комнаты.",
        "tip_anxiety": "Глубокое дыхание, прогулка на свежем воздухе, релаксация.",
        "tip_nausea": "Пить воду небольшими порциями, имбирный чай, лёгкая пища.",
        "tip_cough": "Тёплое питьё, мёд, увлажнение воздуха.",
        "tip_vomiting": "Покой, вода маленькими глотками, лёгкая пища после прекращения рвоты.",
        "tip_heart": "Отдых, контроль пульса, при сильном дискомфорте — врач.",
        "tip_leg_pain": "Растяжка, массаж, отдых, компрессы при необходимости.",
        "tip_numb_hands": "Разминка, контроль позы, при продолжении — врач.",
        "tip_tooth": "Обезболивающее, полоскание, визит к стоматологу.",
        "tip_dry_eyes": "Искусственные слезы, отдых для глаз, контроль влажности.",
        "tip_ear_pain": "Теплый компресс, избегать воды в ухе, при сильной боли — врач.",
        "tip_allergy": "Антигистаминные препараты, избегать аллергенов, проветривание.",
        "tip_cut": "Очистить рану, наложить повязку, наблюдать за инфекцией.",
        "tip_bruise": "Лёд на месте ушиба, покой, при сильном отёке — врач.",
        "tip_foot_pain": "Отдых, массаж, правильная обувь.",
        "tip_flu": "Отдых, много жидкости, жаропонижающее при необходимости.",
        "tip_nasal_congestion": "Промывание носа, увлажнение воздуха, теплое питьё.",
        "tip_stress": "Дыхательные упражнения, прогулки, отдых.",
        "tip_heat": "Охлаждение, вода, лёгкая одежда.",
        "tip_chills": "Тёплая одежда, тёплое питьё, отдых.",
        "tip_dehydration": "Пить воду маленькими порциями, избегать алкоголя и кофеина."
    }
    await cb.message.edit_text("💡 " + mapping.get(cb.data, "Общие рекомендации: отдых, вода, при ухудшении — врач."), reply_markup=kb_back_main())
    await cb.answer()

# ---------------- MEDS ----------------
@dp.callback_query(F.data == "menu_meds")
async def menu_meds(cb: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить лекарство", callback_data="med_add")],
        [InlineKeyboardButton(text="📄 Показать мои лекарства", callback_data="med_list")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
    ])
    await cb.message.edit_text("Лекарства:", reply_markup=kb)
    await cb.answer()

@dp.callback_query(F.data == "med_add")
async def med_add(cb: CallbackQuery):
    await cb.message.edit_text("Напиши в формате: Название - HH:MM", reply_markup=kb_back_main())
    dp.message.register(med_add_wait)
    await cb.answer()

async def med_add_wait(msg: Message):
    text = msg.text.strip()
    if "-" not in text:
        await msg.answer("❌ Формат: Название - HH:MM")
        return
    name, time = map(str.strip, text.split("-", 1))
    if not TIME_RE.match(time):
        await msg.answer("⏰ Время должно быть HH:MM")
        return
    mid = db.add_med(msg.from_user.id, name, time)
    h, m = map(int, time.split(":"))
    scheduler.add_job(lambda uid=msg.from_user.id, n=name: asyncio.create_task(send_med(uid, n)),
                      "cron", hour=h, minute=m, id=f"med_{mid}", replace_existing=True)
    await msg.answer(f"💊 Добавлено: {name} в {time}", reply_markup=kb_main())
    dp.message.unregister(med_add_wait)

@dp.callback_query(F.data == "med_list")
async def med_list(cb: CallbackQuery):
    meds = [m for m in db.get_active_meds() if m["user_id"] == cb.from_user.id]
    if not meds:
        await cb.message.edit_text("У тебя нет лекарств.", reply_markup=kb_back_main())
        return await cb.answer()
    text = "\n".join(f"{m['id']}. {m['name']} — {m['time']}" for m in meds)
    await cb.message.edit_text(text, reply_markup=kb_back_main())
    await cb.answer()

async def send_med(uid, name):
    await bot.send_message(uid, f"💊 Пора принять: {name}")

# ---------------- ALARMS ----------------
@dp.callback_query(F.data == "menu_alarms")
async def menu_alarms(cb: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Установить будильник", callback_data="alarm_add")],
        [InlineKeyboardButton(text="📄 Мои будильники", callback_data="alarm_list")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
    ])
    await cb.message.edit_text("Будильники:", reply_markup=kb)
    await cb.answer()

@dp.callback_query(F.data == "alarm_add")
async def alarm_add(cb: CallbackQuery):
    await cb.message.edit_text("Отправь: HH:MM - Текст будильника", reply_markup=kb_back_main())
    dp.message.register(alarm_add_wait)
    await cb.answer()

async def alarm_add_wait(msg: Message):
    if "-" not in msg.text:
        await msg.answer("❌ Формат: HH:MM - Текст")
        return
    time, label = map(str.strip, msg.text.split("-", 1))
    if not TIME_RE.match(time):
        await msg.answer("⏰ Время должно быть HH:MM")
        return
    aid = db.add_alarm(msg.from_user.id, time, label)
    h, m = map(int, time.split(":"))
    scheduler.add_job(lambda uid=msg.from_user.id, lb=label: asyncio.create_task(send_alarm(uid, lb)),
                      "cron", hour=h, minute=m, id=f"alarm_{aid}", replace_existing=True)
    await msg.answer(f"⏰ Будильник установлен: {time} — {label}", reply_markup=kb_main())
    dp.message.unregister(alarm_add_wait)

async def send_alarm(uid, label):
    await bot.send_message(uid, f"⏰ Будильник: {label}")

@dp.callback_query(F.data == "alarm_list")
async def alarm_list(cb: CallbackQuery):
    alarms = [a for a in db.get_active_alarms() if a["user_id"] == cb.from_user.id]
    if not alarms:
        await cb.message.edit_text("Нет будильников.", reply_markup=kb_back_main())
        return await cb.answer()
    text = "\n".join(f"{a['id']}. {a['time']} — {a['label']}" for a in alarms)
    await cb.message.edit_text(text, reply_markup=kb_back_main())
    await cb.answer()

# ---------------- WATER ----------------
@dp.callback_query(F.data == "menu_water")
async def menu_water(cb: CallbackQuery):
    uid = cb.from_user.id
    goal = db.get_water_goal(uid)
    cur = db.get_water_for_date(uid, datetime.now().strftime("%Y-%m-%d"))
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Выпил стакан", callback_data="water_add"),
         InlineKeyboardButton(text="📊 График (7д)", callback_data="water_plot")],
        [InlineKeyboardButton(text="⚙️ Установить норму", callback_data="water_set_goal"),
         InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
    ])
    await cb.message.edit_text(f"Сегодня: {cur}/{goal} стаканов", reply_markup=kb)
    await cb.answer()

@dp.callback_query(F.data == "water_add")
async def water_add(cb: CallbackQuery):
    uid = cb.from_user.id
    db.add_water_log(uid, datetime.now().strftime("%Y-%m-%d"), 1)
    db.add_log(uid, "water_add", "1 cup")
    await cb.message.edit_text("Отмечено: +1 стакан", reply_markup=kb_back_main())
    await cb.answer()

@dp.callback_query(F.data == "water_plot")
async def water_plot(cb: CallbackQuery):
    uid = cb.from_user.id
    today = datetime.now().date()
    rows = db.get_water_range(uid, (today - timedelta(days=6)).strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d"))
    dates = [(today - timedelta(days=6-i)).strftime("%Y-%m-%d") for i in range(7)]
    counts = [next((r["count"] for r in rows if r["date"] == d), 0) for d in dates]
    plt.figure(figsize=(6,3))
    plt.plot(dates, counts, marker='o')
    plt.title("Вода за 7 дней")
    plt.xlabel("Дата")
    plt.ylabel("Стаканы")
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    buf.seek(0)
    plt.close()
    await bot.send_photo(uid, buf)
    await cb.message.edit_text("График отправлен", reply_markup=kb_back_main())
    await cb.answer()

    # ---------------- SYMPTOMS ----------------
@dp.callback_query(F.data == "menu_symptoms")
async def menu_symptoms(cb: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍ Добавить симптом", callback_data="sym_add")],
        [InlineKeyboardButton(text="📄 Показать сегодня", callback_data="sym_today")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
        ])
    await cb.message.edit_text("Дневник симптомов:", reply_markup=kb)
    await cb.answer()

@dp.callback_query(F.data == "sym_add")
async def sym_add(cb: CallbackQuery):
    await cb.message.edit_text("Опиши симптом (коротко):", reply_markup=kb_back_main())
    dp.message.register(sym_add_wait)
    await cb.answer()

async def sym_add_wait(msg: Message):
    text = msg.text.strip()
    if text.lower() in ("⬅️ назад", "🔙 назад"):
        await msg.answer("Отмена.", reply_markup=kb_main())
        dp.message.unregister(sym_add_wait)
        return
    db.add_symptom(msg.from_user.id, text)
    db.add_log(msg.from_user.id, "symptom_added", text)
    await msg.answer("✅ Симптом записан.", reply_markup=kb_main())
    dp.message.unregister(sym_add_wait)

@dp.callback_query(F.data == "sym_today")
async def sym_today(cb: CallbackQuery):
    date = datetime.now().strftime("%Y-%m-%d")
    rows = db.get_symptoms_for_date(cb.from_user.id, date)
    if not rows:
        await cb.message.edit_text("Сегодня нет записей.", reply_markup=kb_back_main())
    else:
        await cb.message.edit_text("Сегодня:\n" + "\n".join(f"• {r}" for r in rows), reply_markup=kb_back_main())
    await cb.answer()

    # ---------------- TASKS ----------------
@dp.callback_query(F.data == "menu_tasks")
async def menu_tasks(cb: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить задачу", callback_data="task_add")],
        [InlineKeyboardButton(text="📄 Мои задачи", callback_data="task_list")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
    ])
    await cb.message.edit_text("Задачи:", reply_markup=kb)
    await cb.answer()

@dp.callback_query(F.data == "task_add")
async def task_add(cb: CallbackQuery):
    await cb.message.edit_text("Опиши задачу:", reply_markup=kb_back_main())
    dp.message.register(task_add_wait)
    await cb.answer()

async def task_add_wait(msg: Message):
    text = msg.text.strip()
    if text.lower() in ("⬅️ назад", "🔙 назад"):
        await msg.answer("Отмена.", reply_markup=kb_main())
        dp.message.unregister(task_add_wait)
        return
    db.add_task(msg.from_user.id, text)
    db.add_log(msg.from_user.id, "task_added", text)
    await msg.answer("✅ Задача добавлена.", reply_markup=kb_main())
    dp.message.unregister(task_add_wait)

@dp.callback_query(F.data == "task_list")
async def task_list(cb: CallbackQuery):
    rows = db.list_tasks(cb.from_user.id)
    if not rows:
        await cb.message.edit_text("Нет задач.", reply_markup=kb_back_main())
        return await cb.answer()
    kb = InlineKeyboardMarkup(row_width=1)
    text_lines = []
    for r in rows:
        done_mark = "✅" if r["done"] else "▫️"
        text_lines.append(f"{r['id']}. {done_mark} {r['text']}")
        if not r["done"]:
            kb.add(InlineKeyboardButton(text=f"Отметить {r['id']}", callback_data=f"task_done_{r['id']}"))
    kb.add(InlineKeyboardButton(text="🔙 Назад", callback_data="back_main"))
    await cb.message.edit_text("Твои задачи:\n" + "\n".join(text_lines), reply_markup=kb)
    await cb.answer()

@dp.callback_query(F.data.startswith("task_done_"))
async def task_done(cb: CallbackQuery):
    tid = int(cb.data.split("_")[-1])
    db.set_task_done(tid, 1)
    db.add_log(cb.from_user.id, "task_done", str(tid))
    await cb.message.edit_text("✅ Отмечено как выполненное.", reply_markup=kb_back_main())
    await cb.answer()

    # ---------------- PROFILE ----------------
@dp.callback_query(F.data == "menu_profile")
async def menu_profile(cb: CallbackQuery):
    uid = cb.from_user.id
    goal = db.get_water_goal(uid)
    text = f"Профиль:\nID: {uid}\nНорма воды: {goal} стаканов/день"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Изменить норму воды", callback_data="water_set_goal")],
        [InlineKeyboardButton(text="График воды (7д)", callback_data="water_plot")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
    ])
    await cb.message.edit_text(text, reply_markup=kb)
    await cb.answer()


# ---------------- FALLBACK ----------------
@dp.message()
async def fallback(msg: Message):
    await msg.answer("Нажми /start", reply_markup=ReplyKeyboardRemove())

# ---------------- MAIN ----------------
async def main():
    scheduler.start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())


