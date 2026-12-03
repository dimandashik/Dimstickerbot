import os
import asyncio
import threading
import subprocess
import tempfile

import imageio_ffmpeg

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

web = Flask(__name__)

@web.route("/")
def home():
    return "Dimstickerbot is running!"

def start_web():
    port = int(os.environ.get("PORT", 10000))
    web.run(host="0.0.0.0", port=port)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! 🔥 Отправь мне фотографию или видео!"
    )

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ Создаю стикер...")

    photo = update.message.photo[-1]
    file = await photo.get_file()

    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "photo.jpg")
        await file.download_to_drive(path)

        image = Image.open(path).convert("RGBA")
        image.thumbnail((512, 512))

        output = os.path.join(folder, "sticker.webp")
        image.save(output, "WEBP")

        with open(output, "rb") as sticker:
            await update.message.reply_document(
                document=InputFile(sticker, filename="sticker.webp"),
                caption="Готово! 🎉"
            )

def process_video(video_path, folder):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    sticker_path = os.path.join(folder, "animated.webp")
    audio_path = os.path.join(folder, "sound.mp3")

    subprocess.run([
        ffmpeg, "-y",
        "-i", video_path,
        "-t", "3",
        "-vf",
        "fps=12,scale=512:512:force_original_aspect_ratio=decrease,"
        "pad=512:512:(ow-iw)/2:(oh-ih)/2:color=0x00000000",
        "-an",
        "-c:v", "libwebp",
        "-quality", "65",
        "-loop", "0",
        sticker_path
    ], check=True, capture_output=True)

    try:
        subprocess.run([
            ffmpeg, "-y",
            "-i", video_path,
            "-vn",
            "-t", "60",
            "-b:a", "128k",
            audio_path
        ], check=True, capture_output=True)

        has_audio = True

    except subprocess.CalledProcessError:
        has_audio = False

    return sticker_path, audio_path, has_audio

async def video_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message

    await message.reply_text("🎬 Обрабатываю видео...")

    video = message.video or message.document
    file = await video.get_file()

    with tempfile.TemporaryDirectory() as folder:
        video_path = os.path.join(folder, "video.mp4")

        await file.download_to_drive(video_path)

        try:
            sticker, audio, has_audio = await asyncio.to_thread(
                process_video, video_path, folder
            )

            with open(sticker, "rb") as f:
                await message.reply_document(
                    document=InputFile(f, filename="animated.webp"),
                    caption="🎭 Анимированный стикер!"
                )

            if has_audio:
                with open(audio, "rb") as f:
                    await message.reply_audio(
                        audio=InputFile(f, filename="sound.mp3"),
                        caption="🔊 Звук из твоего видео"
                    )
            else:
                await message.reply_text("В видео не удалось найти звук.")

        except Exception as error:
            print("Video error:", error)
            await message.reply_text(
                "Не удалось обработать видео. Попробуй другое."
            )

async def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN!")

    bot = Application.builder().token(TOKEN).build()

    bot.add_handler(CommandHandler("start", start))
    bot.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    bot.add_handler(MessageHandler(
        filters.VIDEO | filters.Document.VIDEO,
        video_handler
    ))

    await bot.initialize()
    await bot.start()
    await bot.updater.start_polling()

    print("Dimstickerbot запущен!")

    await asyncio.Event().wait()

if __name__ == "__main__":
    threading.Thread(target=start_web, daemon=True).start()
    asyncio.run(main())
