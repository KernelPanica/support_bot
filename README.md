# Simple Telegram Support Bot (telebot)

Минимальный бот поддержки на `pyTelegramBotAPI` с конфигурацией через `.env`.

## Что должно быть в `.env`

Скопируй `.env.example` в `.env` и заполни:

- `USE_PROXY` — `true/false`, использовать ли прокси
- `SOCKS5_PROXY` — адрес socks5, например `socks5://user:pass@host:1080`
- `TELEGRAM_API_KEY` — токен бота от BotFather
- `HELPER_IDS` — TG ID помощников через запятую

## Запуск

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python bot.py
```

## Как работает

- Пользователь жмет кнопку `Открыть обращение` (callback)
- Отправляет текст обращения
- Бот пересылает обращение всем `HELPER_IDS` с callback-кнопкой `Ответить пользователю`
- Помощник жмет кнопку и отправляет ответ
- Ответ уходит пользователю
