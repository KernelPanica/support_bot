# Simple Telegram Support Bot (telebot)

Минимальный бот поддержки на `pyTelegramBotAPI` с конфигурацией через `.env`, Docker и Docker Compose.

## 1) Клонирование проекта с GitHub

Замените `YOUR_GITHUB_USERNAME` и `YOUR_REPO_NAME`:

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/YOUR_REPO_NAME.git
cd YOUR_REPO_NAME
```

Если репозиторий приватный, используйте SSH:

```bash
git clone git@github.com:YOUR_GITHUB_USERNAME/YOUR_REPO_NAME.git
cd YOUR_REPO_NAME
```

## 2) Настройка `.env`

Скопируйте шаблон и заполните:

```bash
copy .env.example .env
```

Поля в `.env`:

- `USE_PROXY` — `true/false`, использовать ли прокси
- `SOCKS5_PROXY` — адрес socks5, например `socks5://user:pass@host:1080`
- `PROXY_FALLBACK_NO_PROXY` — если `true`, бот отключит прокси при его недоступности
- `TELEGRAM_API_KEY` — токен бота от BotFather
- `HELPER_IDS` — TG ID помощников через запятую

Пример:

```env
USE_PROXY=false
SOCKS5_PROXY=socks5://user:password@host:1080
PROXY_FALLBACK_NO_PROXY=true
TELEGRAM_API_KEY=123456:ABCDEF_your_bot_token
HELPER_IDS=111111111,222222222
```

## 3) Запуск локально (Python)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python bot.py
```

## 4) Запуск через Docker

```bash
docker build -t support-bot:latest .
docker run --env-file .env --name support-bot --restart unless-stopped support-bot:latest
```

Остановка/запуск:

```bash
docker stop support-bot
docker start support-bot
```

Логи:

```bash
docker logs -f support-bot
```

## 5) Запуск через Docker Compose

```bash
docker compose up -d --build
```

Логи:

```bash
docker compose logs -f
```

Остановка:

```bash
docker compose down
```

## 6) Публикация в Docker Hub (push)

Замените `YOUR_DOCKERHUB_USERNAME` на ваш логин:

```bash
docker login
docker build -t YOUR_DOCKERHUB_USERNAME/support-bot:latest .
docker push YOUR_DOCKERHUB_USERNAME/support-bot:latest
```

Опционально добавьте версию:

```bash
docker tag YOUR_DOCKERHUB_USERNAME/support-bot:latest YOUR_DOCKERHUB_USERNAME/support-bot:v1
docker push YOUR_DOCKERHUB_USERNAME/support-bot:v1
```

## 7) Запуск из Docker Hub (pull + run)

```bash
docker pull YOUR_DOCKERHUB_USERNAME/support-bot:latest
docker run --env-file .env --name support-bot --restart unless-stopped YOUR_DOCKERHUB_USERNAME/support-bot:latest
```

## Как работает бот

- Пользователь жмет кнопку `Открыть обращение` (callback)
- Отправляет текст обращения
- Бот пересылает обращение всем `HELPER_IDS` с callback-кнопкой `Ответить пользователю`
- Помощник жмет кнопку и отправляет ответ
- Ответ уходит пользователю
