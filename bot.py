import os
import tempfile
import subprocess
import logging
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Salom! 🎀\n\n"
        "Ovozli xabar yoki audio fayl yuboring. "
        "Men ovoz ohangini qiz bola ovoziga yaqinlashtirib qaytaraman."
    )


async def change_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    media = msg.voice or msg.audio

    if not media:
        return

    if media.file_size and media.file_size > 20 * 1024 * 1024:
        await msg.reply_text("Fayl 20 MB dan kichik bo‘lishi kerak.")
        return

    status = await msg.reply_text("⏳ Ovoz o‘zgartirilmoqda...")

    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "input"
        output = Path(folder) / "output.ogg"

        try:
            file = await context.bot.get_file(media.file_id)
            await file.download_to_drive(custom_path=str(source))

            result = subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(source),
                    "-af",
                    "asetrate=44100*1.16,aresample=44100,atempo=0.8621",
                    "-c:a", "libopus", "-b:a", "48k",
                    str(output)
                ],
                capture_output=True,
                timeout=120
            )

            if result.returncode != 0 or not output.exists():
                await status.edit_text("Ovoz o‘zgartirilmadi. Qayta urinib ko‘ring.")
                return

            with open(output, "rb") as audio:
                if msg.voice:
                    await msg.reply_voice(voice=audio)
                else:
                    await msg.reply_audio(audio=audio, title="O‘zgartirilgan ovoz")

            await status.delete()

        except Exception:
            logging.exception("Audio error")
            await status.edit_text("Xatolik yuz berdi. Boshqa audio yuboring.")


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN topilmadi")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, change_voice))
    app.run_polling()


if __name__ == "__main__":
    main()
