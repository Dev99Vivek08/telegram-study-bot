"""
keep_alive.py — Uptime Helper

The Flask server is NOT needed here because this Replit project
already runs an Express API server on port 8080 that handles
the /api/ping route for UptimeRobot.

UptimeRobot URL to use:
  https://study-material-hub.dsir61059.replit.app/api/ping

This file is kept so bot.py doesn't crash on import,
but keep_alive() is now a no-op.
"""


def keep_alive():
    print("✅ Keep-alive handled by Express server at /api/ping")
    print("📌 UptimeRobot URL: https://study-material-hub.dsir61059.replit.app/api/ping")
