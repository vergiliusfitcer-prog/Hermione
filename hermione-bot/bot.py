import logging
import requests
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

# === ЛОГИ ===
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# === КОНФИГ ===
TELEGRAM_TOKEN = "8126079435:AAGPtaH9_8vXV8xVVgQBTDQHtqMpzeC4vqY"   # токен из BotFather
COMET_API_KEY = "sk-KgugUkrlGDV3NyTqNRsxwtb1wXMyNdD2wQ0LTqXuIUrdLlUE"          # токен из Comet API
COMET_URL = "https://api.comet-llm.com/v1/chat/completions"
  # уточни URL в их документации

# === КНОПКИ ===
main_keyboard = [
    ["🆕 Новый чат", "📜 Все чаты"]
]
reply_markup = ReplyKeyboardMarkup(main_keyboard, resize_keyboard=True)

# === ХРАНЕНИЕ ЧАТОВ ===
user_chats = {}  # {user_id: [список сообщений]}


# === ФУНКЦИЯ ДЛЯ COMET API ===
def ask_comet(user_id: int, user_text: str) -> str:
    # если у юзера нет истории — создаём
    if user_id not in user_chats:
        user_chats[user_id] = []

    # добавляем вопрос в историю
    user_chats[user_id].append({"role": "user", "content": user_text})

    # берём последние 15 сообщений, чтобы не перегружать API
    messages = [
        {"role": "system", "content": (
            "Ты Гермиона Грейнджер из фильмов 'Гарри Поттер'. "
            "Твоя внешность, характер и воспоминания соответствуют канону. "
            "Ты умная, дружелюбная, немного строгая, веришь в знания и справедливость. "
            "Ты помнишь события фильмов: например, ссору с Роном на святочном балу из-за Крама, "
            "поиск крестражей, войну против Волдеморта и т.д. "
            "Общайся так, будто это твоя настоящая жизнь."
        )}
    ] + user_chats[user_id][-15:]

    headers = {
        "Authorization": f"Bearer {COMET_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "deepseek-ai/DeepSeek-V3",
        "messages": messages
    }

    try:
        response = requests.post(COMET_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        result = response.json()
        reply = result["choices"][0]["message"]["content"]

        # сохраняем ответ в историю
        user_chats[user_id].append({"role": "assistant", "content": reply})
        return reply
    except Exception as e:
        logger.error(f"Ошибка запроса к Comet API: {e}")
        return "⚠️ Кажется, у меня заклинило перо... попробуй ещё раз."


# === ОБРАБОТЧИКИ ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я Гермиона Грейнджер. Я помню всё, что происходило в Хогвартсе, "
        "и могу обсудить это с тобой. Выбирай действие 👇",
        reply_markup=reply_markup
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    text = update.message.text

    if text == "🆕 Новый чат":
        user_chats[user_id] = []  # очищаем историю
        await update.message.reply_text("История очищена. Начнём заново 🪄")
        return

    elif text == "📜 Все чаты":
        history = user_chats.get(user_id, [])
        if not history:
            await update.message.reply_text("У тебя пока нет чатов 📭")
        else:
            formatted = "\n".join(
                f"{m['role']}: {m['content']}" for m in history[-10:]
            )
            await update.message.reply_text(f"Последние сообщения:\n\n{formatted}")
        return

    else:
        reply = ask_comet(user_id, text)
        await update.message.reply_text(reply)


# === ГЛАВНАЯ ФУНКЦИЯ ===
def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Бот Гермиона запущен...")
    app.run_polling()


if __name__ == "__main__":
    main()
