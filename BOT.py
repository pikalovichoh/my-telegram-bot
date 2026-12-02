import os
import logging
import asyncio
from flask import Flask, request, Response

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler,
)

# --- Настройка логирования ---
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- Переменные окружения ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")
MY_CHAT_ID = int(os.environ.get("MY_CHAT_ID"))
# Ссылка на ваш сервис в Render (например: https://my-telegram-bot-9us3.onrender.com)
WEBHOOK_URL = os.environ.get("WEBHOOK_URL")

# --- Flask приложение ---
flask_app = Flask(__name__)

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

# --- Создание и настройка приложения Telegram ---
# Отключаем встроенный updater (опрос), так как используем Webhook
telegram_app = (
    Application.builder()
    .token(BOT_TOKEN)
    .updater(None) 
    .build()
)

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
telegram_app.add_handler(conv_handler)

# --- Маршруты Flask ---
@flask_app.route('/')
def health_check():
    """Этот адрес будет дергать UptimeRobot, чтобы Render не засыпал."""
    return "OK", 200

@flask_app.route('/webhook', methods=['POST'])
def webhook():
    """Сюда Telegram будет присылать сообщения пользователей."""
    if request.method == "POST":
        update = Update.de_json(request.get_json(force=True), telegram_app.bot)
        # Запускаем обработку полученного сообщения
        asyncio.run(telegram_app.process_update(update))
        return Response("ok", status=200)
    return Response("Method Not Allowed", status=405)

# --- Точка входа ---
import asyncio
import uvicorn
from asgiref.wsgi import WsgiToAsgi

# 1. Создаем ASGI-обертку на уровне модуля (Uvicorn будет ее искать)
asgi_app = WsgiToAsgi(flask_app)

# 2. Устанавливаем Webhook при старте
if WEBHOOK_URL:
    logger.info(f"Устанавливаем Webhook на {WEBHOOK_URL}/webhook")
    try:
        # Запускаем асинхронную установку вебхука
        asyncio.run(telegram_app.bot.set_webhook(url=f"{WEBHOOK_URL}/webhook"))
    except Exception as e:
        logger.error(f"Ошибка установки Webhook: {e}")

if __name__ == "__main__":
    # Этот блок нужен только для локального запуска, Uvicorn на Render его пропустит
    uvicorn.run(asgi_app, host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))