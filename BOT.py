import os
import logging
import threading
from flask import Flask

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Получаем токен и ID из переменных окружения
BOT_TOKEN = os.environ.get("BOT_TOKEN")
MY_CHAT_ID = int(os.environ.get("MY_CHAT_ID"))

app = Flask(__name__)

# Этот маршрут будет отвечать на запросы "пингеров"
@app.route('/')
def health_check():
    return "OK", 200

def run_health_server():
    # Render передает порт через переменную окружения PORT
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# Запускаем веб-сервер в фоновом потоке, чтобы он не мешал боту
threading.Thread(target=run_health_server, daemon=True).start()

# --- Логика бота ---
ASK_NAME, ASK_AGE, ASK_REQUEST, ASK_USERNAME = range(4)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Здравствуйте! Пожалуйста, введите ваше имя:")
    return ASK_NAME

async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['name'] = update.message.text
    await update.message.reply_text("Сколько вам лет?")
    return ASK_AGE

async def get_age(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['age'] = update.message.text
    await update.message.reply_text("Опишите ваш запрос:")
    return ASK_REQUEST

async def get_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['request'] = update.message.text
    await update.message.reply_text("Укажите ваш ник в Telegram (не номер телефона):")
    return ASK_USERNAME

async def get_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    username = update.message.text.strip()
    if username.startswith('@'):
        username = username[1:]

    name = context.user_data.get('name', 'Не указано')
    age = context.user_data.get('age', 'Не указано')
    user_request = context.user_data.get('request', 'Не указано')

    report = (
        f"📩 Новая заявка\n\n"
        f"👤 Имя: {name}\n"
        f"🗓 Возраст: {age}\n"
        f"📝 Запрос: {user_request}\n"
        f"🔗 Ник в Telegram: @{username}"
    )

    await context.bot.send_message(chat_id=MY_CHAT_ID, text=report)
    await update.message.reply_text("Спасибо! Ваша заявка отправлена.")
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Диалог отменён.")
    return ConversationHandler.END

def main():
    if not BOT_TOKEN or not MY_CHAT_ID:
        raise ValueError("Не заданы переменные окружения BOT_TOKEN или MY_CHAT_ID")

    # Flask в фоновом потоке
    threading.Thread(target=run_web_server, daemon=True).start()
    logging.info("Flask health-check запущен.")

    app = Application.builder().token(BOT_TOKEN).build()

    # --- ВОТ ЭТОТ БЛОК БЫЛ ПОТЕРЯН ---
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            ASK_AGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_age)],
            ASK_REQUEST: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_request)],
            ASK_USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_username)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv_handler)
    logging.info("Бот запущен и слушает Telegram...")
    app.run_polling()

if __name__ == "__main__":
    main()