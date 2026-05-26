import { Router, type IRouter } from "express";
import { HealthCheckResponse } from "@workspace/api-zod";

const router: IRouter = Router();

router.get("/healthz", (_req, res) => {
  const data = HealthCheckResponse.parse({ status: "ok" });
  res.json(data);
});

router.get("/ping", (_req, res) => {
  const now = new Date().toUTCString();
  res.setHeader("Content-Type", "text/html");
  res.send(`<!DOCTYPE html>
<html>
<head>
  <title>📚 Study Material Bot</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="60">
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: Arial, sans-serif;
      background: #0f0f1a;
      color: #eee;
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 100vh;
      padding: 20px;
    }
    .card {
      background: #1a1a2e;
      border: 1px solid #00d4aa44;
      border-radius: 20px;
      padding: 40px 30px;
      max-width: 420px;
      width: 100%;
      text-align: center;
      box-shadow: 0 8px 40px rgba(0,212,170,0.1);
    }
    .pulse {
      display: inline-block;
      width: 18px; height: 18px;
      background: #00d4aa;
      border-radius: 50%;
      animation: pulse 1.5s infinite;
      vertical-align: middle;
      margin-right: 8px;
    }
    @keyframes pulse {
      0%   { box-shadow: 0 0 0 0 rgba(0,212,170,0.6); }
      70%  { box-shadow: 0 0 0 12px rgba(0,212,170,0); }
      100% { box-shadow: 0 0 0 0 rgba(0,212,170,0); }
    }
    .emoji { font-size: 56px; margin-bottom: 16px; display: block; }
    h1 { color: #fff; font-size: 22px; margin-bottom: 8px; }
    .status-row {
      background: #00d4aa18;
      border: 1px solid #00d4aa55;
      border-radius: 12px;
      padding: 12px 20px;
      margin: 20px 0;
      font-size: 16px;
      font-weight: bold;
      color: #00d4aa;
    }
    .info { color: #888; font-size: 13px; line-height: 1.7; }
    .time {
      margin-top: 20px;
      color: #555;
      font-size: 12px;
      border-top: 1px solid #222;
      padding-top: 16px;
    }
  </style>
</head>
<body>
  <div class="card">
    <span class="emoji">📚</span>
    <h1>Study Material Bot</h1>
    <p class="info">@DevCryptXbot is online and serving students!</p>
    <div class="status-row">
      <span class="pulse"></span> BOT IS ALIVE
    </div>
    <div class="info">
      ✅ Bot running 24/7<br>
      ⚡ Fast file delivery<br>
      🔐 Admin panel secured<br>
      📊 User stats tracking
    </div>
    <div class="time">🕐 Server time: ${now}</div>
  </div>
</body>
</html>`);
});

export default router;
