# config.py
from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

def _get(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()

@dataclass
class Settings:
    # Telegram
    TELEGRAM_BOT_TOKEN: str = _get("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID: str = _get("TELEGRAM_CHAT_ID")

    # Reddit
    REDDIT_CLIENT_ID: str = _get("REDDIT_CLIENT_ID")
    REDDIT_SECRET: str = _get("REDDIT_SECRET")
    REDDIT_USER_AGENT: str = _get("REDDIT_USER_AGENT", "finai-bot/0.1 by juan")

    # Twitter/X
    TWITTER_BEARER_TOKEN: str = _get("TWITTER_BEARER_TOKEN")
    TWITTER_API_KEY: str = _get("TWITTER_API_KEY")
    TWITTER_API_SECRET: str = _get("TWITTER_API_SECRET")

    # News providers
    NEWSAPI_KEY: str = _get("NEWSAPI_KEY")
    GNEWS_KEY: str = _get("GNEWS_KEY")
    MARKETAUX_KEY: str = _get("MARKETAUX_KEY")
    NEWSDATA_IO_KEY: str = _get("NEWSDATA_IO_KEY") or _get("NEWSDATA_KEY") or _get("NEWSDATA_API_KEY")

    # Market data
    FINNHUB_TOKEN: str = _get("FINNHUB_TOKEN") or _get("FINNHUB_API_KEY")

    # ==== IA (NUEVO) ====
    OPENAI_API_KEY: str = _get("OPENAI_API_KEY")
    LLM_MODEL: str = _get("LLM_MODEL", "gpt-4o-mini")  # podés cambiar el modelo si querés

    # Otros
    MAX_NOTICIAS_POR_FUENTE: int = int(os.getenv("MAX_NOTICIAS_POR_FUENTE", "15"))

settings = Settings()

# Compat (constantes)
TELEGRAM_BOT_TOKEN    = settings.TELEGRAM_BOT_TOKEN
TELEGRAM_CHAT_ID      = settings.TELEGRAM_CHAT_ID
REDDIT_CLIENT_ID      = settings.REDDIT_CLIENT_ID
REDDIT_SECRET         = settings.REDDIT_SECRET
REDDIT_USER_AGENT     = settings.REDDIT_USER_AGENT
TWITTER_BEARER_TOKEN  = settings.TWITTER_BEARER_TOKEN
TWITTER_API_KEY       = settings.TWITTER_API_KEY
TWITTER_API_SECRET    = settings.TWITTER_API_SECRET
NEWSAPI_KEY           = settings.NEWSAPI_KEY
GNEWS_KEY             = settings.GNEWS_KEY
MARKETAUX_KEY         = settings.MARKETAUX_KEY
NEWSDATA_IO_KEY       = settings.NEWSDATA_IO_KEY
FINNHUB_TOKEN         = settings.FINNHUB_TOKEN
OPENAI_API_KEY        = settings.OPENAI_API_KEY   # NUEVO
LLM_MODEL             = settings.LLM_MODEL        # NUEVO
MAX_NOTICIAS_POR_FUENTE = settings.MAX_NOTICIAS_POR_FUENTE
# config.py
import os
from dotenv import load_dotenv
load_dotenv()

class Settings:
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_TOKEN = TELEGRAM_BOT_TOKEN  # alias

settings = Settings()
# config.py
import os
from dotenv import load_dotenv
load_dotenv()

class Settings:
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_TOKEN = TELEGRAM_BOT_TOKEN  # alias

settings = Settings()
