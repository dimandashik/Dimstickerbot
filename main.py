import os
import io
from PIL import Image
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("BOT_TOKEN")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👑 Добро пожаловать в Dimstickerbot PRO!\n\n"
        "Отправь мне фотографию, и я превращу её в стикер! 🔥"
    )


async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = await update.message.reply_text("⏳ Создаю стикер...")

    try:
        file = await update.message.photo[-1].get_file()
        data = await file.download_as_bytearray()

        img = Image.open(io.BytesIO(data)).convert("RGBA")
        img.thumbnail((512, 512))

        output = io.BytesIO()
        img.save(output, format="WEBP")
        output.seek(0)

        await update.message.reply_sticker(
            sticker=output
        )

        await message.delete()

    except Exception as e:
        await message.edit_text("Ошибка при создании стикера 😢")


async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN не установлен")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO, photo))

    print("Dimstickerbot запущен!")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await __import__("asyncio").Event().wait()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
