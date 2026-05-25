import sys
import os
from loguru import logger
from config import LOG_LEVEL, LOG_FILE, LOG_MAX_BYTES, LOG_BACKUP_COUNT, LOGS_DIR

os.makedirs(LOGS_DIR, exist_ok=True)

logger.remove()

logger.add(
    sys.stdout,
    level=LOG_LEVEL,
    colorize=True,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
)

logger.add(
    LOG_FILE,
    level=LOG_LEVEL,
    rotation=LOG_MAX_BYTES,
    retention=LOG_BACKUP_COUNT,
    compression="zip",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    encoding="utf-8",
)

def get_logger(name: str):
    return logger.bind(name=name)
