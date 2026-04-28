import os
import json
import asyncio
from datetime import datetime, time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes, MessageHandler, filters
)

TOKEN = os.environ.get("BOT_TOKEN", "ВАШ_ТОКЕН_СЮДА")
TASKS_FILE = "tasks.json"

def load_tasks():
    if os.path.exists(TASKS_FILE):
        with open(TASKS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    with open(TASKS_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)

def get_today_key():
    return datetime.now().strftime("%Y-%m-%d")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я твой планировщик задач 🗂\n\n"
        "Команды:\n"
        "/add Название задачи — добавить задачу\n"
        "/list — список задач на сегодня\n"
        "/done — отметить задачи выполненными\n"
        "/clear — очистить все задачи\n"
        "/help — помощь"
    )

async def add_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Напиши задачу после команды.\nПример: /add Сделать фото завтраков")
        return
    task_text = " ".join(context.args)
    tasks = load_tasks()
    tasks.append({
        "id": len(tasks) + 1,
        "text": task_text,
        "done": False,
        "date": get_today_key(),
        "created_at": datetime.now().strftime("%H:%M")
    })
    save_tasks(tasks)
    await update.message.reply_text(f"✅ Добавил: {task_text}")

async def list_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tasks = load_tasks()
    today = get_today_key()
    today_tasks = [t for t in tasks if t["date"] == today]

    if not today_tasks:
        await update.message.reply_text(
            "Задач на сегодня нет.\nДобавь: /add Название задачи"
        )
        return

    done_count = sum(1 for t in today_tasks if t["done"])
    total = len(today_tasks)
    percent = int(done_count / total * 100)
    bar_filled = int(percent / 10)
    bar = "█" * bar_filled + "░" * (10 - bar_filled)

    text = f"📋 Задачи на сегодня [{done_count}/{total}]\n{bar} {percent}%\n\n"
    for t in today_tasks:
        icon = "✅" if t["done"] else "⬜"
        text += f"{icon} {t['id']}. {t['text']}\n"

    text += "\nОтметь выполненное: /done 1 2 3"
    await update.message.reply_text(text)

async def done_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Укажи номера задач.\nПример: /done 1 3 5\nИли /done all — все выполнены"
        )
        return

    tasks = load_tasks()
    today = get_today_key()
    today_tasks = [t for t in tasks if t["date"] == today]

    if context.args[0] == "all":
        ids_to_mark = [t["id"] for t in today_tasks]
    else:
        try:
            ids_to_mark = [int(x) for x in context.args]
        except ValueError:
            await update.message.reply_text("Напиши номера через пробел. Пример: /done 1 2 3")
            return

    marked = []
    for t in tasks:
        if t["id"] in ids_to_mark and t["date"] == today:
            t["done"] = True
            marked.append(t["text"])

    save_tasks(tasks)

    if marked:
        text = "Отлично! Выполнено:\n" + "\n".join(f"✅ {m}" for m in marked)
        done_count = sum(1 for t in tasks if t["date"] == today and t["done"])
        total = len(today_tasks)
        if done_count == total:
            text += "\n\n🎉 Все задачи выполнены! Красавчик!"
        await update.message.reply_text(text)
    else:
        await update.message.reply_text("Задачи с такими номерами не найдены.")

async def clear_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    today = get_today_key()
    tasks = load_tasks()
    tasks = [t for t in tasks if t["date"] != today]
    save_tasks(tasks)
    await update.message.reply_text("🗑 Все задачи на сегодня удалены.")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 Команды:\n\n"
        "/add Текст — добавить задачу\n"
        "/list — посмотреть все задачи\n"
        "/done 1 2 — отметить задачи 1 и 2 выполненными\n"
        "/done all — отметить все выполненными\n"
        "/clear — удалить все задачи на сегодня\n\n"
        "Или просто напиши задачу текстом — добавлю автоматически!"
    )

async def text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if text.startswith("/"):
        return
    tasks = load_tasks()
    tasks.append({
        "id": len(tasks) + 1,
        "text": text,
        "done": False,
        "date": get_today_key(),
        "created_at": datetime.now().strftime("%H:%M")
    })
    save_tasks(tasks)
    await update.message.reply_text(f"✅ Добавил в список: {text}\n\nПосмотреть все: /list")

async def morning_reminder(context: ContextTypes.DEFAULT_TYPE):
    chat_id = context.job.data
    await context.bot.send_message(
        chat_id=chat_id,
        text="☀️ Доброе утро! Напиши /list чтобы посмотреть задачи на сегодня, или добавь новые через /add"
    )

async def setup_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    context.job_queue.run_daily(
        morning_reminder,
        time=time(8, 0),
        data=chat_id,
        name=str(chat_id)
    )
    await update.message.reply_text("⏰ Буду напоминать каждое утро в 8:00!")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_task))
    app.add_handler(CommandHandler("list", list_tasks))
    app.add_handler(CommandHandler("done", done_task))
    app.add_handler(CommandHandler("clear", clear_tasks))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("remind", setup_reminder))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message))
    print("Бот запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()
