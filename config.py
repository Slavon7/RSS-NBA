# config.py

import os
from dotenv import load_dotenv

load_dotenv()

# Google AI Studio
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

# Налаштування для скрейпера
SCRAPE_DAYS_LIMIT = 4
HISTORY_DAYS_LIMIT = 30

# Налаштування моделі
GEMINI_MODEL_ID = "gemini-2.5-flash-lite"


# Telegram
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
ADMIN_IDS = [int(x) for x in os.environ["ADMIN_IDS"].split(",")]
