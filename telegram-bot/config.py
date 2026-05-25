import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_IDS = list(map(int, os.getenv("ADMIN_IDS", "123456789").split(",")))
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin@1234")
ADMIN_SESSION_MINUTES = int(os.getenv("ADMIN_SESSION_MINUTES", "30"))
ADMIN_MAX_ATTEMPTS = int(os.getenv("ADMIN_MAX_ATTEMPTS", "3"))
ADMIN_LOCKOUT_MINUTES = int(os.getenv("ADMIN_LOCKOUT_MINUTES", "10"))
FORCE_SUB_CHANNEL = os.getenv("FORCE_SUB_CHANNEL", "@your_channel")
FORCE_SUB_CHANNEL_ID = int(os.getenv("FORCE_SUB_CHANNEL_ID", "-100123456789"))

MONGODB_URI = os.getenv("MONGODB_URI", "")
USE_MONGODB = bool(MONGODB_URI)

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
LOGS_DIR = os.path.join(os.path.dirname(__file__), "logs")
BACKUP_DIR = os.path.join(os.path.dirname(__file__), "backups")

USERS_FILE = os.path.join(DATA_DIR, "users.json")
MATERIALS_FILE = os.path.join(DATA_DIR, "materials.json")
STATS_FILE = os.path.join(DATA_DIR, "stats.json")

CACHE_TTL = int(os.getenv("CACHE_TTL", "300"))
CACHE_MAX_SIZE = int(os.getenv("CACHE_MAX_SIZE", "500"))

SPAM_WINDOW = int(os.getenv("SPAM_WINDOW", "5"))
SPAM_MAX_MESSAGES = int(os.getenv("SPAM_MAX_MESSAGES", "5"))
SPAM_BAN_DURATION = int(os.getenv("SPAM_BAN_DURATION", "60"))

FILES_PER_PAGE = int(os.getenv("FILES_PER_PAGE", "5"))

BOT_NAME = "📚 Study Material Bot"
BOT_VERSION = "2.0.0"

CATEGORIES = {
    "class_11": "📗 Class 11",
    "class_12": "📘 Class 12",
    "wbjee": "🎯 WBJEE",
    "cuet": "🏫 CUET",
    "notes": "📝 Notes",
    "pyqs": "📄 PYQs",
    "books": "📚 Books",
    "lectures": "🎥 Lectures",
    "important_pdfs": "⭐ Important PDFs",
}

SUBJECTS = {
    "physics": "⚛️ Physics",
    "chemistry": "🧪 Chemistry",
    "mathematics": "📐 Mathematics",
    "biology": "🧬 Biology",
    "english": "📖 English",
}

AI_ENABLED = os.getenv("AI_ENABLED", "false").lower() == "true"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.path.join(LOGS_DIR, "bot.log")
LOG_MAX_BYTES = 10 * 1024 * 1024
LOG_BACKUP_COUNT = 5

BACKUP_INTERVAL_HOURS = int(os.getenv("BACKUP_INTERVAL_HOURS", "24"))
