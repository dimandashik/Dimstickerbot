import os
import asyncio
import threading
from io import BytesIO

from flask import Flask
from PIL import Image

from telegram import Update, InputFile
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("BOT_TOKEN")

# Веб-сервер для Render
web = Flask(__name__)

@web.route("/")
def home():
    return "Dimstickerbot is running!"

def start_web():
    port = int(os.environ.get("PORT", 10000))
    web.run(host="0.0.0.0", port=port)

# Команда /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! 👋 Отправь мне фотографию, и я сделаю из неё стикер для WhatsApp!"
    )

# Обработка фотографий
async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ Делаю стикер...")

    photo = update.message.photo[-1]
    file = await photo.get_file()

    image_bytes = BytesIO()
    await file.download_to_memory(image_bytes)
    image_bytes.seek(0)

    image = Image.open(image_bytes).convert("RGBA")
    image.thumbnail((512, 512))

    output = BytesIO()
    image.save(output, format="WEBP")
    output.seek(0)

    await update.message.reply_sticker(
        sticker=InputFile(output, filename="sticker.webp")
    )

async def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в Render Environment!")

    bot = Application.builder().token(TOKEN).build()

    bot.add_handler(CommandHandler("start", start))
    bot.add_handler(MessageHandler(filters.PHOTO, photo_handler))

    await bot.initialize()
    await bot.start()
    await bot.updater.start_polling()

    print("Dimstickerbot запущен!")

    await asyncio.Event().wait()

if __name__ == "__main__":
    threading.Thread(target=start_web, daemon=True).start()
    asyncio.run(main())
