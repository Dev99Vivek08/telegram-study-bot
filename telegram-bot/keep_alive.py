"""
keep_alive.py — 24/7 Uptime System for Replit

This file runs a tiny Flask web server in the background.
UptimeRobot pings this server every 5 minutes to prevent
Replit from sleeping, keeping your bot online 24/7.
"""

from flask import Flask
from threading import Thread
import datetime

# Create a Flask web app
app = Flask(__name__)


# This is the page UptimeRobot will ping
@app.route("/")
def home():
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>📚 Study Material Bot</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {{
                font-family: Arial, sans-serif;
                background: #1a1a2e;
                color: #eee;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
                margin: 0;
                text-align: center;
            }}
            .card {{
                background: #16213e;
                border: 1px solid #0f3460;
                border-radius: 16px;
                padding: 40px;
                max-width: 400px;
                width: 90%;
                box-shadow: 0 8px 32px rgba(0,0,0,0.4);
            }}
            .status {{ color: #00d4aa; font-size: 48px; margin-bottom: 10px; }}
            h1 {{ color: #e94560; margin: 10px 0; }}
            p {{ color: #aaa; font-size: 14px; }}
            .badge {{
                background: #00d4aa22;
                border: 1px solid #00d4aa;
                color: #00d4aa;
                padding: 6px 16px;
                border-radius: 20px;
                font-size: 13px;
                display: inline-block;
                margin-top: 16px;
            }}
            .time {{ color: #666; font-size: 12px; margin-top: 20px; }}
        </style>
    </head>
    <body>
        <div class="card">
            <div class="status">✅</div>
            <h1>📚 Study Material Bot</h1>
            <p>Your Telegram bot is running and online!</p>
            <div class="badge">🟢 ALIVE</div>
            <div class="time">🕐 Last ping: {now} UTC</div>
        </div>
    </body>
    </html>
    """


# Health check endpoint for UptimeRobot (lightweight JSON response)
@app.route("/health")
def health():
    return {
        "status": "ok",
        "bot": "Study Material Bot",
        "alive": True,
        "time": datetime.datetime.now().isoformat(),
    }


def run():
    """Start the Flask server — runs on port 8080, accessible from outside."""
    app.run(
        host="0.0.0.0",   # Accept connections from anywhere (required for Replit)
        port=8080,         # Replit exposes this port publicly
        debug=False,       # Keep False in production
        use_reloader=False # Prevents double-start in threaded mode
    )


def keep_alive():
    """
    Launch the Flask server in a background thread so it doesn't
    block the Telegram bot from running at the same time.
    """
    t = Thread(target=run, daemon=True)
    t.start()
    print("✅ Keep-alive server started on port 8080")
