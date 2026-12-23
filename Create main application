import sqlite3
import os
from datetime import datetime, timezone
from collections import Counter

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(
    title="Color Trading Signal Bot",
    version="1.0.0"
)

DB_NAME = os.getenv("DATABASE_PATH", "color_signals.db")

PLATFORMS = ["amarclub"]


def get_color(number):
    if number in (0, 5):
        return "VIOLET"
    if number in (1, 3, 7, 9):
        return "GREEN"
    return "RED"


def get_size(number):
    return "BIG" if number >= 5 else "SMALL"


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform TEXT NOT NULL,
                period TEXT NOT NULL,
                number INTEGER NOT NULL,
                color TEXT NOT NULL,
                size TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(platform, period)
            )
        """)


init_db()


class ResultInput(BaseModel):
    platform: str = "amarclub"
    period: str = Field(min_length=1, max_length=100)
    number: int = Field(ge=0, le=9)


@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!DOCTYPE html>
    <html>
    <head>
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>Color Trading Signal Bot</title>
      <style>
        body {
          background:#080d16;
          color:white;
          font-family:Arial;
          padding:20px;
          text-align:center;
        }
        .panel {
          max-width:430px;
          margin:25px auto;
          padding:22px;
          background:#141e2d;
          border-radius:16px;
        }
        input,button {
          box-sizing:border-box;
          width:100%;
          padding:14px;
          margin:8px 0;
          border-radius:9px;
          border:0;
          font-size:16px;
        }
        button {
          background:#00df75;
          color:#06150d;
          font-weight:bold;
        }
        .muted {color:#9aa9bb}
      </style>
    </head>
    <body>
      <h1 style="color:#00ed83">COLOR TRADING BOT</h1>
      <p class="muted">AMARCLUB WINGO ANALYSIS</p>
      <div class="panel">
        <h2>Result Entry</h2>
        <input id="period" placeholder="Enter Round / Period ID">
        <input id="number" type="number" min="0" max="9"
               placeholder="Enter result number (0-9)">
        <button onclick="saveResult()">SAVE RESULT</button>
        <p id="message" class="muted"></p>
        <hr>
        <h2>Analysis</h2>
        <button onclick="loadAnalysis()">VIEW ANALYSIS</button>
        <pre id="analysis" style="white-space:pre-wrap"></pre>
        <h2>Previous Results</h2>
        <button onclick="loadHistory()">VIEW HISTORY</button>
        <pre id="history" style="white-space:pre-wrap"></pre>
      </div>
      <p class="muted">Historical analysis only. No guaranteed predictions.</p>
      <script>
        async function saveResult() {
          const period = document.getElementById("period").value;
          const number = Number(document.getElementById("number").value);
          const message = document.getElementById("message");

          if (!period || !Number.isInteger(number) ||
              number < 0 || number > 9) {
            message.textContent = "Enter a period and a number from 0 to 9.";
            return;
          }

          const response = await fetch("/results", {
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({
              platform:"amarclub",
              period:period,
              number:number
            })
          });

          const data = await response.json();
          message.textContent = response.ok
            ? "Saved: " + data.color + " / " + data.size
            : (data.detail || "Could not save result");
        }

        async function loadAnalysis() {
          const response = await fetch("/analyze/amarclub");
          const data = await response.json();
          document.getElementById("analysis").textContent =
            JSON.stringify(data, null, 2);
        }

        async function loadHistory() {
          const response = await fetch("/history/amarclub");
          const data = await response.json();
          document.getElementById("history").textContent =
            JSON.stringify(data.history, null, 2);
        }
      </script>
    </body>
    </html>
    """


@app.get("/health")
def health():
    return {"status": "running"}


@app.post("/results")
def add_result(data: ResultInput):
    if data.platform not in PLATFORMS:
        raise HTTPException(400, "Unknown platform")

    color = get_color(data.number)
    size = get_size(data.number)

    try:
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute("""
                INSERT INTO results
                (platform, period, number, color, size, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                data.platform,
                data.period,
                data.number,
                color,
                size,
                datetime.now(timezone.utc).isoformat()
            ))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Period already saved")

    return {
        "message": "Result saved",
        "period": data.period,
        "number": data.number,
        "color": color,
        "size": size
    }


@app.get("/history/{platform}")
def history(platform: str, limit: int = 50):
    if platform not in PLATFORMS:
        raise HTTPException(400, "Unknown platform")

    limit = max(1, min(limit, 500))

    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT period, number, color, size, created_at
            FROM results
            WHERE platform=?
            ORDER BY id DESC LIMIT ?
        """, (platform, limit)).fetchall()

    return {
        "platform": platform,
        "history": [dict(row) for row in rows]
    }


@app.get("/analyze/{platform}")
def analyze(platform: str):
    if platform not in PLATFORMS:
        raise HTTPException(400, "Unknown platform")

    with sqlite3.connect(DB_NAME) as conn:
        rows = conn.execute("""
            SELECT number, color, size FROM results
            WHERE platform=?
            ORDER BY id DESC LIMIT 100
        """, (platform,)).fetchall()

    total = len(rows)

    if total < 20:
        return {
            "status": "insufficient_data",
            "saved_results": total,
            "message": "Save at least 20 results for basic statistics."
        }

    numbers = Counter(row[0] for row in rows)
    colors = Counter(row[1] for row in rows)
    sizes = Counter(row[2] for row in rows)

    return {
        "status": "historical_analysis",
        "sample_size": total,
        "number_frequency_percent": {
            str(n): round(numbers[n] * 100 / total, 2)
            for n in range(10)
        },
        "color_frequency_percent": {
            c: round(colors[c] * 100 / total, 2)
            for c in ["RED", "GREEN", "VIOLET"]
        },
        "size_frequency_percent": {
            s: round(sizes[s] * 100 / total, 2)
            for s in ["BIG", "SMALL"]
        },
        "notice": "Past frequency does not guarantee future results."
    }
