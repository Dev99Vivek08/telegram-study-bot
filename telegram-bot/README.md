# 📚 Study Material Telegram Bot

A fully advanced, production-ready Telegram bot for sharing study materials with students. Built with Python and `python-telegram-bot` v21.

---

## 🗂️ Folder Structure

```
telegram-bot/
├── bot.py                  # Main entry point
├── config.py               # All configuration (reads from .env)
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variables template
│
├── handlers/               # Telegram update handlers
│   ├── __init__.py
│   ├── start.py            # /start, main menu, force-subscribe
│   ├── categories.py       # Category/subject/file browsing & downloads
│   ├── search.py           # /search command & text search
│   ├── stats.py            # /stats, /fullstats
│   ├── admin.py            # Admin panel: upload, remove, backup, list
│   ├── broadcast.py        # /broadcast to all users
│   └── ai.py               # /ai — optional AI Q&A (OpenAI)
│
├── utils/                  # Shared utilities
│   ├── __init__.py
│   ├── database.py         # JSON + MongoDB database layer
│   ├── keyboards.py        # All InlineKeyboardMarkup builders
│   ├── decorators.py       # @admin_only, @anti_spam, @force_subscribe
│   ├── cache.py            # TTL caches + anti-spam tracker
│   ├── backup.py           # Backup creation & scheduled job
│   └── logger.py           # Loguru-based logging (console + file)
│
├── data/                   # Auto-created JSON database files
│   ├── materials.json
│   ├── users.json
│   └── stats.json
│
├── logs/                   # Auto-created log files
│   └── bot.log
│
└── backups/                # Auto-created backup ZIPs
```

---

## ⚙️ Setup Guide

### 1. Prerequisites
- Python 3.11 or newer
- A Telegram Bot Token from [@BotFather](https://t.me/BotFather)
- A Telegram channel for force-subscribe

### 2. Clone / Download
```bash
cd telegram-bot
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
```
Edit `.env` with your values (see Environment Variables section below).

### 5. Run the bot
```bash
python bot.py
```

---

## 🔐 Environment Variables

| Variable | Required | Description |
|---|---|---|
| `BOT_TOKEN` | ✅ | Your bot token from @BotFather |
| `ADMIN_IDS` | ✅ | Comma-separated Telegram user IDs of admins |
| `FORCE_SUB_CHANNEL` | ✅ | Channel username e.g. `@mychannel` |
| `FORCE_SUB_CHANNEL_ID` | ✅ | Channel numeric ID e.g. `-100123456789` |
| `MONGODB_URI` | ❌ | MongoDB Atlas URI (leave blank to use JSON) |
| `CACHE_TTL` | ❌ | Cache lifetime in seconds (default: 300) |
| `SPAM_WINDOW` | ❌ | Anti-spam window in seconds (default: 5) |
| `SPAM_MAX_MESSAGES` | ❌ | Max messages per window (default: 5) |
| `SPAM_BAN_DURATION` | ❌ | Spam ban duration in seconds (default: 60) |
| `FILES_PER_PAGE` | ❌ | Files shown per pagination page (default: 5) |
| `AI_ENABLED` | ❌ | Enable AI features: `true` or `false` |
| `OPENAI_API_KEY` | ❌ | OpenAI key (only needed if AI_ENABLED=true) |
| `BACKUP_INTERVAL_HOURS` | ❌ | Backup interval in hours (default: 24) |
| `LOG_LEVEL` | ❌ | `DEBUG`, `INFO`, `WARNING`, `ERROR` |

### How to get your Telegram user ID:
Message [@userinfobot](https://t.me/userinfobot) on Telegram — it replies with your numeric ID.

### How to get your channel ID:
1. Forward any message from the channel to [@userinfobot](https://t.me/userinfobot)
2. It shows the channel ID (starts with `-100`)

---

## 🤖 Bot Commands

| Command | Who | Description |
|---|---|---|
| `/start` | Everyone | Start the bot, show main menu |
| `/search [query]` | Everyone | Search study materials |
| `/stats` | Everyone | View public bot stats |
| `/help` | Everyone | Show help message |
| `/ai [question]` | Everyone | Ask AI a study question |
| `/admin` | Admin | Open admin control panel |
| `/broadcast` | Admin | Send message to all users |
| `/fullstats` | Admin | View full statistics |

---

## 📊 Example Database Structure

### materials.json
```json
{
  "categories": {
    "class_11": {
      "physics": [
        {
          "id": "class_11_physics_1700000000",
          "name": "Physics Chapter 1 - Units and Measurements",
          "file_id": "BQACAgIAAxkBAAIB...",
          "file_type": "pdf",
          "caption": "",
          "category": "class_11",
          "subject": "physics",
          "uploader_id": 123456789,
          "uploaded_at": "2025-01-15T10:30:00",
          "downloads": 42
        }
      ]
    }
  }
}
```

### users.json
```json
{
  "users": {
    "987654321": {
      "username": "john_student",
      "first_name": "John",
      "joined_at": "2025-01-10T08:00:00",
      "last_active": "2025-01-15T10:00:00",
      "total_downloads": 15,
      "is_banned": false
    }
  },
  "metadata": { "total": 1 }
}
```

---

## 🚀 Deployment Instructions

### Option 1: Replit

1. Create a new Replit with Python template
2. Upload all files from the `telegram-bot/` folder
3. In Replit Secrets, add each environment variable from `.env.example`
4. In the Shell tab, run: `pip install -r requirements.txt`
5. Set the run command to: `python bot.py`
6. Click **Run**
7. Use [UptimeRobot](https://uptimerobot.com) to keep it alive (ping the Replit URL every 5 minutes)

### Option 2: Railway

1. Push your code to GitHub
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Select your repo
4. Go to **Variables** tab → add all env vars from `.env.example`
5. Set the **Start Command**: `python bot.py`
6. Railway auto-deploys on every git push

### Option 3: Render

1. Push to GitHub
2. Go to [render.com](https://render.com) → New → **Background Worker**
3. Connect your GitHub repo
4. Set **Build Command**: `pip install -r requirements.txt`
5. Set **Start Command**: `python bot.py`
6. Add all environment variables in the **Environment** tab
7. Click **Create Background Worker**

### Option 4: VPS / Local Server

```bash
# Install screen or tmux
sudo apt install screen -y

# Start bot in background
screen -S studybot
python bot.py
# Press Ctrl+A then D to detach

# Or use systemd for production
sudo nano /etc/systemd/system/studybot.service
```

Systemd service file:
```ini
[Unit]
Description=Study Material Telegram Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/telegram-bot
ExecStart=/usr/bin/python3 bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable studybot
sudo systemctl start studybot
sudo systemctl status studybot
```

---

## 🛡️ Admin Guide

### First-time setup
1. Start the bot (`/start`) — you won't see the admin panel yet
2. Open `config.py` and add your Telegram user ID to `ADMIN_IDS` (or set `ADMIN_IDS` in `.env`)
3. Restart the bot
4. Now `/admin` will show the full admin panel

### Uploading Materials
1. Send `/admin` → tap **📤 Upload Material**
2. Select **category** → **subject** → send a **name**
3. Send the **file** (PDF, ZIP, image, video, document)
4. Bot saves the file ID and confirms upload

### Removing Materials
1. Send `/admin` → tap **🗑️ Remove Material**
2. Copy the material ID shown in the list
3. Paste/send the ID — bot removes it instantly

### Broadcasting
1. Send `/admin` → tap **📢 Broadcast**
2. Send your message (text, photo, video, or document)
3. Review the preview with recipient count
4. Tap **✅ Confirm** to send to all users

---

## 🔮 AI Integration (Optional)

To enable AI-powered study Q&A:

1. Get an API key from [OpenAI](https://platform.openai.com)
2. Set in `.env`:
   ```
   AI_ENABLED=true
   OPENAI_API_KEY=sk-your-key-here
   ```
3. Restart bot — users can now use `/ai What is Newton's law?`

---

## 📦 MongoDB Setup (Optional)

By default the bot uses JSON files. For scale (10k+ users), use MongoDB:

1. Create a free cluster at [MongoDB Atlas](https://cloud.mongodb.com)
2. Get the connection string (URI)
3. Set in `.env`: `MONGODB_URI=mongodb+srv://...`
4. Restart bot — data is automatically stored in MongoDB

---

## 🔒 Security Notes

- **Never share your BOT_TOKEN** — revoke it immediately at @BotFather if exposed
- Admin IDs are stored server-side — users cannot self-promote
- Anti-spam: 5 messages per 5 seconds → 60-second cooldown (configurable)
- Force-subscribe: users must join your channel before using the bot
- Backups are sent directly to admin(s) as encrypted ZIP files

---

## 📞 Support

If you encounter issues:
1. Check `logs/bot.log` for detailed error messages
2. Set `LOG_LEVEL=DEBUG` in `.env` for verbose output
3. Ensure all required env vars are set correctly
