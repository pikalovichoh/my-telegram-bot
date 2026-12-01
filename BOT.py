import os
import logging
import threading
from flask import Flask

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN")
MY_CHAT_ID = int(os.environ.get("MY_CHAT_ID"))

web_app = Flask(__name__)

@web_app.route('/')
def health_check():
    # Простой ответ, подтверждающий, что сервис жив
    return "Bot is alive", 200

def run_web_server():
    # Render передает порт через переменную окружения PORT
    port = int(os.environ.get("PORT", 8080))
    # host='0.0.0.0' обязателен для доступа извне
    web_app.run(host='0.0.0.0', port=port)


ASK_NAME, ASK_AGE, ASK_REQUEST, ASK_USERNAME = range(4)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Здравствуйте! Пожалуйста, введите ваше имя:")
    return ASK_NAME



def main():
    if not BOT_TOKEN or not MY_CHAT_ID:
        raise ValueError("Не заданы переменные окружения BOT_TOKEN или MY_CHAT_ID")

    threading.Thread(target=run_web_server, daemon=True).start()
    logging.info("Веб-сервер для health-check запущен в фоновом потоке.")


    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(conv_handler)
    logging.info("Бот запущен и работает...")
    app.run_polling()

if __name__ == "__main__":
    main()