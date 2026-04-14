import logging
import os
import time
from typing import Dict, List

import telebot
import requests
from dotenv import load_dotenv
from telebot.apihelper import ApiTelegramException
from telebot import apihelper, types


def parse_bool(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def parse_helper_ids(raw_ids: str | None) -> List[int]:
    if not raw_ids:
        return []
    result: List[int] = []
    for part in raw_ids.split(","):
        part = part.strip()
        if not part:
            continue
        result.append(int(part))
    return result


load_dotenv()

TOKEN = os.getenv("TELEGRAM_API_KEY", "").strip()
USE_PROXY = parse_bool(os.getenv("USE_PROXY"))
SOCKS5_PROXY = os.getenv("SOCKS5_PROXY", "").strip()
HELPER_IDS = parse_helper_ids(os.getenv("HELPER_IDS"))
PROXY_FALLBACK_NO_PROXY = parse_bool(os.getenv("PROXY_FALLBACK_NO_PROXY", "true"))

if not TOKEN:
    raise RuntimeError("TELEGRAM_API_KEY is not set in .env")

if USE_PROXY:
    if not SOCKS5_PROXY:
        raise RuntimeError("USE_PROXY=true but SOCKS5_PROXY is empty")
    try:
        import socks  # type: ignore  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(
            "SOCKS proxy requires PySocks. Install it with: python -m pip install PySocks"
        ) from exc
    apihelper.proxy = {"https": SOCKS5_PROXY}

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

# user_id -> True, user is expected to send support text
waiting_user_message: Dict[int, bool] = {}

# helper_id -> target_user_id, helper is expected to send reply text
waiting_helper_reply: Dict[int, int] = {}


def user_menu() -> types.InlineKeyboardMarkup:
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Открыть обращение", callback_data="support_open"))
    markup.add(types.InlineKeyboardButton("Отмена", callback_data="support_cancel"))
    return markup


def helper_reply_button(user_id: int) -> types.InlineKeyboardMarkup:
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Ответить пользователю", callback_data=f"reply:{user_id}"))
    return markup


def send_to_helper(helper_id: int, text: str, reply_markup: types.InlineKeyboardMarkup) -> bool:
    try:
        bot.send_message(helper_id, text, reply_markup=reply_markup)
        return True
    except ApiTelegramException as exc:
        # Most common reason: helper never started chat with the bot (chat not found).
        logging.warning("Cannot send to helper %s: %s", helper_id, exc)
        return False


def check_proxy_connectivity() -> bool:
    if not USE_PROXY:
        return True
    try:
        # A lightweight API call to ensure proxy works before polling.
        bot.get_me()
        logging.info("SOCKS5 proxy check passed")
        return True
    except requests.exceptions.RequestException as exc:
        logging.error("SOCKS5 proxy check failed: %s", exc)
        return False


def run_polling_forever() -> None:
    while True:
        try:
            bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=20)
        except requests.exceptions.RequestException as exc:
            logging.error("Network error in polling: %s", exc)
            logging.info("Retry polling in 5 seconds...")
            time.sleep(5)
        except Exception as exc:
            logging.exception("Unexpected polling error: %s", exc)
            logging.info("Retry polling in 5 seconds...")
            time.sleep(5)


@bot.message_handler(commands=["start"])
def on_start(message: types.Message) -> None:
    waiting_user_message.pop(message.from_user.id, None)
    bot.send_message(
        message.chat.id,
        "Привет! Я бот поддержки.\nНажми кнопку ниже, чтобы создать обращение.",
        reply_markup=user_menu(),
    )


@bot.callback_query_handler(func=lambda call: call.data in {"support_open", "support_cancel"})
def on_user_callbacks(call: types.CallbackQuery) -> None:
    user_id = call.from_user.id
    if call.data == "support_open":
        waiting_user_message[user_id] = True
        bot.answer_callback_query(call.id, "Ожидаю сообщение")
        bot.send_message(call.message.chat.id, "Опиши проблему одним сообщением.")
        return

    waiting_user_message.pop(user_id, None)
    bot.answer_callback_query(call.id, "Обращение отменено")
    bot.send_message(call.message.chat.id, "Ок, обращение отменено.", reply_markup=user_menu())


@bot.callback_query_handler(func=lambda call: call.data.startswith("reply:"))
def on_helper_reply_callback(call: types.CallbackQuery) -> None:
    if call.from_user.id not in HELPER_IDS:
        bot.answer_callback_query(call.id, "Нет доступа", show_alert=True)
        return

    target_user_id = int(call.data.split(":", maxsplit=1)[1])
    waiting_helper_reply[call.from_user.id] = target_user_id
    bot.answer_callback_query(call.id, "Введите ответ пользователю")
    bot.send_message(call.message.chat.id, f"Напиши ответ пользователю <code>{target_user_id}</code> одним сообщением.")


@bot.message_handler(func=lambda message: message.from_user.id in HELPER_IDS)
def on_helper_message(message: types.Message) -> None:
    helper_id = message.from_user.id
    target_user_id = waiting_helper_reply.get(helper_id)
    if target_user_id is None:
        return

    bot.send_message(target_user_id, f"Ответ поддержки:\n\n{message.text}")
    bot.send_message(message.chat.id, "Ответ отправлен пользователю.")
    waiting_helper_reply.pop(helper_id, None)


@bot.message_handler(func=lambda message: message.from_user.id not in HELPER_IDS)
def on_user_message(message: types.Message) -> None:
    user_id = message.from_user.id
    if not waiting_user_message.get(user_id):
        bot.send_message(
            message.chat.id,
            "Чтобы отправить обращение, нажми кнопку:",
            reply_markup=user_menu(),
        )
        return

    waiting_user_message.pop(user_id, None)
    text = (
        f"Новое обращение\n"
        f"От: @{message.from_user.username or 'без username'}\n"
        f"User ID: <code>{user_id}</code>\n\n"
        f"{message.text}"
    )
    delivered_count = 0
    failed_helpers: List[int] = []
    for helper_id in HELPER_IDS:
        ok = send_to_helper(helper_id, text, reply_markup=helper_reply_button(user_id))
        if ok:
            delivered_count += 1
        else:
            failed_helpers.append(helper_id)

    if delivered_count > 0:
        bot.send_message(
            message.chat.id,
            "Спасибо! Передал обращение помощникам. Если нужно еще одно, нажми кнопку:",
            reply_markup=user_menu(),
        )
    else:
        bot.send_message(
            message.chat.id,
            (
                "Не удалось доставить обращение помощникам.\n"
                "Попроси помощников открыть диалог с ботом и нажать /start, затем попробуй снова."
            ),
            reply_markup=user_menu(),
        )

    if failed_helpers:
        logging.warning("Undelivered helper IDs: %s", failed_helpers)


if __name__ == "__main__":
    logging.info("Support bot started")
    proxy_ok = check_proxy_connectivity()
    if USE_PROXY and not proxy_ok and PROXY_FALLBACK_NO_PROXY:
        logging.warning("Proxy is unavailable. Switching to direct connection.")
        apihelper.proxy = None
    elif USE_PROXY and not proxy_ok:
        raise RuntimeError("Proxy is unavailable and PROXY_FALLBACK_NO_PROXY=false")

    run_polling_forever()
