import os
import json
import shutil
import asyncio
from datetime import datetime
from utils.logger import get_logger
import config

log = get_logger(__name__)

os.makedirs(config.BACKUP_DIR, exist_ok=True)


async def create_backup() -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(config.BACKUP_DIR, f"backup_{timestamp}")
    os.makedirs(backup_path, exist_ok=True)

    files_to_backup = [
        config.USERS_FILE,
        config.MATERIALS_FILE,
        config.STATS_FILE,
    ]

    backed_up = []
    for src in files_to_backup:
        if os.path.exists(src):
            dst = os.path.join(backup_path, os.path.basename(src))
            shutil.copy2(src, dst)
            backed_up.append(os.path.basename(src))

    archive = shutil.make_archive(backup_path, "zip", backup_path)
    shutil.rmtree(backup_path)

    _cleanup_old_backups(keep=10)

    log.info(f"Backup created: {archive} ({backed_up})")
    return archive


def _cleanup_old_backups(keep: int = 10):
    backups = sorted(
        [f for f in os.listdir(config.BACKUP_DIR) if f.endswith(".zip")],
        reverse=True,
    )
    for old in backups[keep:]:
        os.remove(os.path.join(config.BACKUP_DIR, old))
        log.info(f"Removed old backup: {old}")


async def scheduled_backup_job(context):
    try:
        path = await create_backup()
        size_kb = os.path.getsize(path) / 1024
        for admin_id in config.ADMIN_IDS:
            try:
                await context.bot.send_document(
                    chat_id=admin_id,
                    document=open(path, "rb"),
                    caption=(
                        f"🗄️ <b>Scheduled Backup</b>\n\n"
                        f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                        f"📦 Size: {size_kb:.1f} KB\n"
                        f"✅ Backup successful!"
                    ),
                    parse_mode="HTML",
                )
            except Exception as e:
                log.error(f"Failed to send backup to admin {admin_id}: {e}")
    except Exception as e:
        log.error(f"Scheduled backup failed: {e}")
