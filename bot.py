# 🌟 Ultimate Telegram Study Scheduler Bot (FINAL CLEAN VERSION)
# Features:
# 1. Subject icons
# 2. 12-hour time format (AM/PM)
# 3. Missed-task alerts
# 4. Weekly reset (Monday)
# 5. Different schedules for Mon–Fri
# 6. Streak system
# 7. Inline menu (working)
# 8. Add / Edit / Delete tasks
# Railway-ready ✅

import json
import asyncio
import os
from datetime import datetime, timedelta
from pathlib import Path

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    CallbackQueryHandler,
)

TOKEN = os.environ.get("TOKEN")
DATA_FILE = Path("schedule.json")

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

# -------------------- Utilities --------------------

def load_data():
    if not DATA_FILE.exists():
        return {}
    return json.loads(DATA_FILE.read_text())


def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=2))


def subject_icon(subject: str) -> str:
    s = subject.lower()
    if "math" in s:
        return "📘"
    if "phys" in s:
        return "🔬"
    if "chem" in s:
        return "⚗️"
    if "eng" in s:
        return "📖"
    if "code" in s or "python" in s:
        return "💻"
    return "📝"


def beauty(title: str, body: str) -> str:
    return f"✨ *{title}* ✨\n\n{body}"


def parse_time(t: str):
    return datetime.strptime(t, "%I:%M %p")

# -------------------- Inline Menu --------------------

async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("➕ Add Task", callback_data="menu_add")],
        [InlineKeyboardButton("📅 View Today", callback_data="menu_view")],
        [InlineKeyboardButton("🔥 View Streak", callback_data="menu_streak")],
    ]
    await update.message.reply_text(
        beauty("Main Menu", "Choose an option:"),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )

# -------------------- Commands --------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    data = load_data()

    if user_id not in data:
        data[user_id] = {
            "streak": 0,
            "last_done": None,
            "schedule": {day: {} for day in DAYS},
        }
        save_data(data)

    await main_menu(update, context)


async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        day = context.args[0]
        time_ = f"{context.args[1]} {context.args[2]}".upper()
        subject = " ".join(context.args[3:])

        if day not in DAYS:
            return await update.message.reply_text("❌ Invalid day")

        user_id = str(update.effective_user.id)
        data = load_data()

        data[user_id]["schedule"][day][time_] = {"subject": subject, "done": False}
        save_data(data)

        await update.message.reply_text(
            beauty("Added", f"📅 {day}\n⏰ `{time_}`\n{subject_icon(subject)} *{subject}*"),
            parse_mode="Markdown",
        )
    except:
        await update.message.reply_text("❌ Usage: /add Monday 04:30 PM Maths")


async def edit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        day = context.args[0]
        old_time = f"{context.args[1]} {context.args[2]}".upper()
        new_time = f"{context.args[3]} {context.args[4]}".upper()
        subject = " ".join(context.args[5:])

        if day not in DAYS:
            return await update.message.reply_text("❌ Invalid day")

        user_id = str(update.effective_user.id)
        data = load_data()

        data[user_id]["schedule"][day].pop(old_time)
        data[user_id]["schedule"][day][new_time] = {"subject": subject, "done": False}
        save_data(data)

        await update.message.reply_text(
            beauty("Updated", f"📅 {day}\n⏰ `{new_time}`\n{subject_icon(subject)} *{subject}*"),
            parse_mode="Markdown",
        )
    except:
        await update.message.reply_text("❌ Usage: /edit Monday 04:30 PM 05:00 PM Maths")


async def delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        day = context.args[0]
        time_ = f"{context.args[1]} {context.args[2]}".upper()

        user_id = str(update.effective_user.id)
        data = load_data()

        task = data[user_id]["schedule"][day].pop(time_)
        save_data(data)

        await update.message.reply_text(
            beauty("Deleted", f"📅 {day}\n🗑 {subject_icon(task['subject'])} *{task['subject']}* at `{time_}`"),
            parse_mode="Markdown",
        )
    except:
        await update.message.reply_text("❌ Usage: /delete Monday 04:30 PM")


async def schedule(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    data = load_data()

    today = datetime.now().strftime("%A")
    if today not in DAYS:
        return await update.message.reply_text("📭 No school today")

    sched = data[user_id]["schedule"][today]
    if not sched:
        return await update.message.reply_text("📭 No tasks today")

    text = f"📅 *{today} Schedule*\n\n"
    for t in sorted(sched, key=parse_time):
        item = sched[t]
        status = "✅" if item["done"] else "⏳"
        text += f"{status} `{t}` — {subject_icon(item['subject'])} *{item['subject']}*\n"

    await update.message.reply_text(text, parse_mode="Markdown")

# -------------------- Buttons --------------------

async def reminder_buttons(t: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Done", callback_data=f"done|{t}")]
    ])


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = str(query.from_user.id)
    data = load_data()

    if query.data == "menu_view":
        return await schedule(update, context)

    if query.data == "menu_streak":
        return await query.edit_message_text(
            beauty("Your Streak", f"🔥 Current streak: *{data[user_id]['streak']} days*"),
            parse_mode="Markdown",
        )

    if query.data == "menu_add":
        return await query.edit_message_text(
            beauty("Add Task", "Use:\n`/add Monday 04:30 PM Maths`"),
            parse_mode="Markdown",
        )

    action, t = query.data.split("|")
    today = datetime.now().strftime("%A")

    task = data[user_id]["schedule"][today][t]

    if action == "done":
        task["done"] = True
        today_date = datetime.now().date().isoformat()

        if data[user_id]["last_done"] != today_date:
            data[user_id]["streak"] += 1
            data[user_id]["last_done"] = today_date

        save_data(data)

        await query.edit_message_text(
            beauty(
                "Completed",
                f"🎉 {subject_icon(task['subject'])} *{task['subject']}* done!\n🔥 Streak: {data[user_id]['streak']}",
            ),
            parse_mode="Markdown",
        )

# -------------------- Reminder Loop --------------------

async def reminder_loop(app):
    last_reset = None

    while True:
        now = datetime.now()
        now_str = now.strftime("%I:%M %p")
        today = now.strftime("%A")
        data = load_data()

        if today == "Monday" and last_reset != now.date():
            for u in data.values():
                for d in DAYS:
                    for task in u["schedule"][d].values():
                        task["done"] = False
            save_data(data)
            last_reset = now.date()

        for user_id, udata in data.items():
            if today not in DAYS:
                continue

            sched = udata["schedule"][today]

            if now_str in sched and not sched[now_str]["done"]:
                await app.bot.send_message(
                    chat_id=int(user_id),
                    text=beauty(
                        "Time to Study",
                        f"⏰ `{now_str}`\n{subject_icon(sched[now_str]['subject'])} *{sched[now_str]['subject']}*",
                    ),
                    parse_mode="Markdown",
                    reply_markup=await reminder_buttons(now_str),
                )

            late = (now - timedelta(minutes=15)).strftime("%I:%M %p")
            if late in sched and not sched[late]["done"]:
                await app.bot.send_message(
                    chat_id=int(user_id),
                    text=beauty(
                        "Missed Task",
                        f"👀 You missed `{late}`\n{subject_icon(sched[late]['subject'])} *{sched[late]['subject']}*",
                    ),
                    parse_mode="Markdown",
                )

        await asyncio.sleep(60)

# -------------------- Main --------------------

def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CommandHandler("edit", edit))
    app.add_handler(CommandHandler("delete", delete))
    app.add_handler(CommandHandler("schedule", schedule))
    app.add_handler(CallbackQueryHandler(button_handler))

    app.job_queue.run_once(lambda _: asyncio.create_task(reminder_loop(app)), 1)

    print("🤖 Ultimate Study Bot Running...")
    app.run_polling()


if __name__ == "__main__":
    main()
