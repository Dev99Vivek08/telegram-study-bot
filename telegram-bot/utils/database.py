import json
import os
import asyncio
from datetime import datetime, date
from typing import Optional, Any
from utils.logger import get_logger
from utils.cache import materials_cache, users_cache, stats_cache, invalidate_materials_cache
import config

log = get_logger(__name__)

for d in [config.DATA_DIR, config.LOGS_DIR, config.BACKUP_DIR]:
    os.makedirs(d, exist_ok=True)

_DB_LOCK = asyncio.Lock()

_DEFAULT_MATERIALS: dict = {
    "categories": {k: {} for k in config.CATEGORIES},
    "metadata": {"version": "1.0", "created_at": datetime.now().isoformat()},
}

_DEFAULT_USERS: dict = {"users": {}, "metadata": {"total": 0}}

_DEFAULT_STATS: dict = {
    "total_users": 0,
    "daily_active": {},
    "total_uploads": 0,
    "total_downloads": 0,
    "created_at": datetime.now().isoformat(),
}


def _load_json(path: str, default: dict) -> dict:
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(default, f, indent=2, ensure_ascii=False)
        return default.copy()
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        log.error(f"Error loading {path}: {e}. Using defaults.")
        return default.copy()


def _save_json(path: str, data: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    os.replace(tmp, path)


class Database:
    def __init__(self):
        self._materials: Optional[dict] = None
        self._users: Optional[dict] = None
        self._stats: Optional[dict] = None
        self._mongo_client = None
        self._mongo_db = None

    async def init(self):
        if config.USE_MONGODB:
            await self._init_mongo()
        else:
            self._materials = _load_json(config.MATERIALS_FILE, _DEFAULT_MATERIALS)
            self._users = _load_json(config.USERS_FILE, _DEFAULT_USERS)
            self._stats = _load_json(config.STATS_FILE, _DEFAULT_STATS)
        log.info("Database initialized.")

    async def _init_mongo(self):
        try:
            import motor.motor_asyncio
            self._mongo_client = motor.motor_asyncio.AsyncIOMotorClient(config.MONGODB_URI)
            self._mongo_db = self._mongo_client["studybot"]
            await self._mongo_client.admin.command("ping")
            log.info("MongoDB connected.")
        except Exception as e:
            log.error(f"MongoDB connection failed: {e}. Falling back to JSON.")
            config.USE_MONGODB = False
            self._materials = _load_json(config.MATERIALS_FILE, _DEFAULT_MATERIALS)
            self._users = _load_json(config.USERS_FILE, _DEFAULT_USERS)
            self._stats = _load_json(config.STATS_FILE, _DEFAULT_STATS)

    async def _save_materials(self):
        if config.USE_MONGODB:
            await self._mongo_db.materials.replace_one(
                {"_id": "main"}, {"_id": "main", **self._materials}, upsert=True
            )
        else:
            _save_json(config.MATERIALS_FILE, self._materials)
        invalidate_materials_cache()

    async def _save_users(self):
        if config.USE_MONGODB:
            pass
        else:
            _save_json(config.USERS_FILE, self._users)

    async def _save_stats(self):
        if config.USE_MONGODB:
            await self._mongo_db.stats.replace_one(
                {"_id": "main"}, {"_id": "main", **self._stats}, upsert=True
            )
        else:
            _save_json(config.STATS_FILE, self._stats)

    async def register_user(self, user_id: int, username: str, first_name: str) -> bool:
        async with _DB_LOCK:
            uid = str(user_id)
            is_new = False
            if config.USE_MONGODB:
                existing = await self._mongo_db.users.find_one({"_id": uid})
                if not existing:
                    await self._mongo_db.users.insert_one({
                        "_id": uid,
                        "username": username,
                        "first_name": first_name,
                        "joined_at": datetime.now().isoformat(),
                        "last_active": datetime.now().isoformat(),
                        "total_downloads": 0,
                        "is_banned": False,
                    })
                    is_new = True
                else:
                    await self._mongo_db.users.update_one(
                        {"_id": uid}, {"$set": {"last_active": datetime.now().isoformat()}}
                    )
            else:
                if uid not in self._users["users"]:
                    self._users["users"][uid] = {
                        "username": username,
                        "first_name": first_name,
                        "joined_at": datetime.now().isoformat(),
                        "last_active": datetime.now().isoformat(),
                        "total_downloads": 0,
                        "is_banned": False,
                    }
                    self._users["metadata"]["total"] = len(self._users["users"])
                    is_new = True
                else:
                    self._users["users"][uid]["last_active"] = datetime.now().isoformat()
                await self._save_users()

            today = date.today().isoformat()
            if config.USE_MONGODB:
                await self._mongo_db.stats.update_one(
                    {"_id": "main"},
                    {
                        "$inc": {f"daily_active.{today}": 1, **({"total_users": 1} if is_new else {})},
                    },
                    upsert=True,
                )
            else:
                if is_new:
                    self._stats["total_users"] = len(self._users["users"])
                self._stats.setdefault("daily_active", {})
                self._stats["daily_active"][today] = self._stats["daily_active"].get(today, 0) + 1
                await self._save_stats()

            return is_new

    async def get_total_users(self) -> int:
        cache_key = "total_users"
        if cache_key in stats_cache:
            return stats_cache[cache_key]
        if config.USE_MONGODB:
            count = await self._mongo_db.users.count_documents({})
        else:
            count = len(self._users["users"])
        stats_cache[cache_key] = count
        return count

    async def get_daily_active(self) -> int:
        today = date.today().isoformat()
        if config.USE_MONGODB:
            doc = await self._mongo_db.stats.find_one({"_id": "main"})
            return (doc or {}).get("daily_active", {}).get(today, 0)
        return self._stats.get("daily_active", {}).get(today, 0)

    async def get_stats(self) -> dict:
        total = await self.get_total_users()
        daily = await self.get_daily_active()
        if config.USE_MONGODB:
            doc = await self._mongo_db.stats.find_one({"_id": "main"}) or {}
            uploads = doc.get("total_uploads", 0)
            downloads = doc.get("total_downloads", 0)
        else:
            uploads = self._stats.get("total_uploads", 0)
            downloads = self._stats.get("total_downloads", 0)
        return {
            "total_users": total,
            "daily_active": daily,
            "total_uploads": uploads,
            "total_downloads": downloads,
        }

    async def get_all_users(self) -> list[dict]:
        if config.USE_MONGODB:
            cursor = self._mongo_db.users.find({})
            return [u async for u in cursor]
        return [
            {"_id": uid, **data}
            for uid, data in self._users["users"].items()
        ]

    async def add_material(
        self,
        category: str,
        subject: str,
        name: str,
        file_id: str,
        file_type: str,
        caption: str = "",
        uploader_id: int = 0,
    ) -> str:
        async with _DB_LOCK:
            mat_id = f"{category}_{subject}_{int(datetime.now().timestamp())}"
            material = {
                "id": mat_id,
                "name": name,
                "file_id": file_id,
                "file_type": file_type,
                "caption": caption,
                "category": category,
                "subject": subject,
                "uploader_id": uploader_id,
                "uploaded_at": datetime.now().isoformat(),
                "downloads": 0,
            }
            if config.USE_MONGODB:
                await self._mongo_db.materials.insert_one({"_id": mat_id, **material})
                await self._mongo_db.stats.update_one(
                    {"_id": "main"}, {"$inc": {"total_uploads": 1}}, upsert=True
                )
            else:
                self._materials.setdefault("categories", {}).setdefault(category, {}).setdefault(subject, [])
                self._materials["categories"][category].setdefault(subject, []).append(material)
                self._stats["total_uploads"] = self._stats.get("total_uploads", 0) + 1
                await self._save_materials()
                await self._save_stats()
            log.info(f"Material added: {mat_id} by {uploader_id}")
            return mat_id

    async def remove_material(self, mat_id: str) -> bool:
        async with _DB_LOCK:
            if config.USE_MONGODB:
                result = await self._mongo_db.materials.delete_one({"_id": mat_id})
                return result.deleted_count > 0
            else:
                for cat, subjects in self._materials.get("categories", {}).items():
                    for subj, files in subjects.items():
                        for i, m in enumerate(files):
                            if m.get("id") == mat_id:
                                self._materials["categories"][cat][subj].pop(i)
                                await self._save_materials()
                                return True
            return False

    async def get_materials(
        self, category: str, subject: str, page: int = 0
    ) -> tuple[list[dict], int]:
        cache_key = f"mats_{category}_{subject}"
        if cache_key in materials_cache:
            all_mats = materials_cache[cache_key]
        else:
            if config.USE_MONGODB:
                cursor = self._mongo_db.materials.find(
                    {"category": category, "subject": subject}
                ).sort("uploaded_at", -1)
                all_mats = [m async for m in cursor]
            else:
                all_mats = (
                    self._materials.get("categories", {})
                    .get(category, {})
                    .get(subject, [])
                )
                all_mats = list(reversed(all_mats))
            materials_cache[cache_key] = all_mats

        per_page = config.FILES_PER_PAGE
        total = len(all_mats)
        start = page * per_page
        end = start + per_page
        return all_mats[start:end], total

    async def search_materials(self, query: str) -> list[dict]:
        query_lower = query.lower()
        results = []
        if config.USE_MONGODB:
            cursor = self._mongo_db.materials.find(
                {"name": {"$regex": query, "$options": "i"}}
            ).limit(20)
            results = [m async for m in cursor]
        else:
            for cat_data in self._materials.get("categories", {}).values():
                for subj_data in cat_data.values():
                    for m in subj_data:
                        if query_lower in m.get("name", "").lower():
                            results.append(m)
        return results[:20]

    async def increment_downloads(self, mat_id: str):
        if config.USE_MONGODB:
            await self._mongo_db.materials.update_one(
                {"_id": mat_id}, {"$inc": {"downloads": 1}}
            )
            await self._mongo_db.stats.update_one(
                {"_id": "main"}, {"$inc": {"total_downloads": 1}}, upsert=True
            )
        else:
            for cat_data in self._materials.get("categories", {}).values():
                for subj_data in cat_data.values():
                    for m in subj_data:
                        if m.get("id") == mat_id:
                            m["downloads"] = m.get("downloads", 0) + 1
            self._stats["total_downloads"] = self._stats.get("total_downloads", 0) + 1
            await self._save_materials()
            await self._save_stats()

    async def get_all_materials_flat(self) -> list[dict]:
        if config.USE_MONGODB:
            cursor = self._mongo_db.materials.find({})
            return [m async for m in cursor]
        results = []
        for cat_data in self._materials.get("categories", {}).values():
            for subj_data in cat_data.values():
                results.extend(subj_data)
        return results

    async def close(self):
        if self._mongo_client:
            self._mongo_client.close()


db = Database()
