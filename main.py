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

DB_NAME = 
import os
import sqlite3
from datetime import datetime, timezone
from collections import Counter

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(
    title="Color Trading Signal Bot",
    version="2.0.0"
)

DB_NAME = os.getenv("DATABASE_PATH", "color_signals.db")
PLATFORM = "amarclub"

TIMEFRAMES = ["30s", "1m", "3m", "5m"]


# -----------------------------
# RESULT RULES
# -----------------------------

def get_color(number):
    if number == 0:
        return "RED + VIOLET"
    if number == 5:
        return "GREEN + VIOLET"
    if number in (1, 3, 7, 9):
        return "GREEN"
    return "RED"


def get_size(number):
    return "BIG" if number >= 5 else "SMALL"


# -----------------------------
# DATABASE
# -----------------------------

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


# -----------------------------
# INPUT MODEL
# -----------------------------

class ResultInput(BaseModel):
    platform: str = "amarclub"
    period: str = Field(min_length=1, max_length=100)
    number: int = Field(ge=0, le=9)


# -----------------------------
# DATABASE HELPERS
# -----------------------------

def get_results(limit=100):
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT period, number, color, size, created_at
            FROM results
            WHERE platform=?
            ORDER BY id DESC
            LIMIT ?
        """, (PLATFORM, limit)).fetchall()

    return [dict(row) for row in rows]


# -----------------------------
# SIGNAL ANALYSIS
# -----------------------------

def generate_signal(timeframe):
    rows = get_results(100)
    total = len(rows)

    if total < 20:
        return {
            "status": "insufficient_data",
            "timeframe": timeframe,
            "sample_size": total,
            "message": "At least 20 saved results are required.",
            "notice": "No reliable signal available."
        }

    recent = rows[:30]

    sizes = Counter(r["size"] for r in recent)
    colors = Counter()

    for r in recent:
        for color in r["color"].split(" + "):
            colors[color] += 1

    big = sizes["BIG"]
    small = sizes["SMALL"]

    if big > small:
        size_signal = "BIG"
    elif small > big:
        size_signal = "SMALL"
    else:
        size_signal = "NO CLEAR TREND"

    red = colors["RED"]
    green = colors["GREEN"]
    violet = colors["VIOLET"]

    color_values = {
        "RED": red,
        "GREEN": green,
        "VIOLET": violet
    }

    highest = max(color_values.values())
    winners = [
        c for c, v in color_values.items()
        if v == highest
    ]

    color_signal = (
        winners[0] if len(winners) == 1
        else "NO CLEAR TREND"
    )

    return {
        "status": "historical_analysis",
        "timeframe": timeframe,
        "sample_size": len(recent),
        "size_signal": size_signal,
        "color_signal": color_signal,
        "size_frequency": {
            "BIG": big,
            "SMALL": small
        },
        "color_frequency": color_values,
        "notice": "Historical frequency only. Not a prediction."
    }


# -----------------------------
# MAIN DASHBOARD
# -----------------------------

@app.get("/", response_class=HTMLResponse)
def home():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
 content="width=device-width, initial-scale=1">

<title>Color Trading Signal Bot</title>

<style>
* {box-sizing:border-box}

body {
 margin:0;
 background:#080f1c;
 color:#f5f8ff;
 font-family:Arial,sans-serif;
}

header {
 background:#101d30;
 padding:20px 14px;
 text-align:center;
 border-bottom:1px solid #24364c;
}

header h1 {
 color:#00e88b;
 margin:0;
 font-size:23px;
}

header p {
 color:#91a7c0;
 font-size:12px;
 margin-bottom:0;
}

.container {
 max-width:850px;
 margin:auto;
 padding:15px;
}

.card {
 background:#132238;
 border:1px solid #243b55;
 border-radius:15px;
 padding:18px;
 margin-bottom:16px;
}

h2 {
 font-size:18px;
 margin-top:0;
 color:#e9f4ff;
}

.muted {
 color:#9aacc2;
 font-size:12px;
}

select,input {
 width:100%;
 padding:13px;
 border-radius:9px;
 border:1px solid #344a64;
 background:#091526;
 color:white;
 margin:7px 0;
 font-size:15px;
}

button {
 width:100%;
 padding:13px;
 border:0;
 border-radius:9px;
 background:#00dc82;
 color:#07170f;
 font-size:15px;
 font-weight:bold;
 margin-top:8px;
 cursor:pointer;
}

button.secondary {
 background:#263c58;
 color:white;
}

.grid {
 display:grid;
 grid-template-columns:repeat(2,1fr);
 gap:10px;
}

.stat {
 background:#0a1728;
 padding:15px;
 border-radius:10px;
 text-align:center;
 border:1px solid #253d57;
}

.stat strong {
 display:block;
 font-size:22px;
 margin-top:8px;
}

.signal {
 text-align:center;
 padding:22px 10px;
 background:#09182a;
 border-radius:12px;
 border:1px solid #29415b;
 margin-top:12px;
}

.signal strong {
 display:block;
 font-size:30px;
 margin:8px;
 color:#00ed91;
}

.signal .color {
 color:#ffd36b;
}

pre {
 white-space:pre-wrap;
 word-break:break-word;
 color:#b7d4ed;
 font-size:12px;
}

table {
 width:100%;
 border-collapse:collapse;
 font-size:12px;
}

td,th {
 padding:10px 5px;
 text-align:center;
 border-bottom:1px solid #30435a;
}

footer {
 text-align:center;
 padding:20px;
 color:#8298b1;
 font-size:11px;
}

@media(max-width:420px) {
 .grid {grid-template-columns:1fr 1fr}
 header h1 {font-size:20px}
}
</style>
</head>

<body>

<header>
<h1>COLOR TRADING BOT</h1>
<p>AMARCLUB WINGO ANALYSIS</p>
</header>

<div class="container">

<div class="card">
<h2>Signal Dashboard</h2>
<p class="muted">
Historical statistical analysis
</p>

<label>Choose Timeframe</label>

<select id="timeframe" onchange="updateTimer()">
<option value="30s">30 Seconds</option>
<option value="1m">1 Minute</option>
<option value="3m">3 Minutes</option>
<option value="5m">5 Minutes</option>
</select>

<div class="grid">
<div class="stat">
<span class="muted">COUNTDOWN</span>
<strong id="timer">00:30</strong>
</div>

<div class="stat">
<span class="muted">PLATFORM</span>
<strong style="font-size:17px">AMAR CLUB</strong>
</div>
</div>

<button onclick="loadSignal()">ANALYZE SIGNAL</button>

<div class="signal">
<p class="muted">BIG / SMALL INDICATION</p>
<strong id="sizeSignal">--</strong>
<p class="muted">COLOR INDICATION</p>
<strong class="color" id="colorSignal">--</strong>
<p class="muted" id="signalInfo">
Save results to start analysis.
</p>
</div>
</div>


<div class="card">
<h2>Result Entry</h2>

<input id="period"
placeholder="Enter Round / Period Number">

<input id="number"
type="number" min="0" max="9"
placeholder="Enter Result Number (0-9)">

<button onclick="saveResult()">SAVE RESULT</button>

<p id="message" class="muted"></p>
</div>


<div class="card">
<h2>Statistical Analysis</h2>

<div class="grid">
<div class="stat">
<span class="muted">BIG</span>
<strong id="bigCount">--</strong>
</div>

<div class="stat">
<span class="muted">SMALL</span>
<strong id="smallCount">--</strong>
</div>

<div class="stat">
<span class="muted">RED</span>
<strong id="redCount">--</strong>
</div>

<div class="stat">
<span class="muted">GREEN</span>
<strong id="greenCount">--</strong>
</div>
</div>

<button class="secondary"
onclick="loadAnalysis()">
REFRESH ANALYSIS
</button>

<pre id="analysis"></pre>
</div>


<div class="card">
<h2>Previous Results</h2>

<button class="secondary"
onclick="loadHistory()">
VIEW HISTORY
</button>

<div style="overflow-x:auto">
<table>
<thead>
<tr>
<th>Round</th>
<th>Number</th>
<th>Color</th>
<th>Size</th>
</tr>
</thead>
<tbody id="history">
<tr><td colspan="4">No results loaded</td></tr>
</tbody>
</table>
</div>
</div>

<footer>
AMARCLUB COLOR ANALYSIS PLATFORM<br>
Historical analysis is not a guarantee of future outcomes.
</footer>

</div>


<script>

let timerInterval = null;

function timeframeSeconds() {
 const value = document.getElementById("timeframe").value;

 return {
  "30s":30,
  "1m":60,
  "3m":180,
  "5m":300
 }[value];
}

function updateTimer() {
 if(timerInterval) clearInterval(timerInterval);

 function tick() {
  const duration = timeframeSeconds();
  const now = Math.floor(Date.now()/1000);
  const remaining = duration - (now % duration);

  const m = Math.floor(remaining/60);
  const s = remaining%60;

  document.getElementById("timer").textContent =
   String(m).padStart(2,"0") + ":" +
   String(s).padStart(2,"0");
 }

 tick();
 timerInterval = setInterval(tick,1000);
}

async function saveResult() {
 const period = document.getElementById("period").value.trim();
 const raw = document.getElementById("number").value;
 const number = Number(raw);
 const msg = document.getElementById("message");

 if(!period || raw === "" ||
    !Number.isInteger(number) ||
    number < 0 || number > 9) {
  msg.textContent = "Enter a period and result from 0 to 9.";
  return;
 }

 try {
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

  if(!response.ok) {
   msg.textContent = data.detail || "Save failed";
   return;
  }

  msg.textContent =
   "Saved: " + data.color + " / " + data.size;

  document.getElementById("number").value = "";

  await loadHistory();
  await loadAnalysis();
  await loadSignal();

 } catch(error) {
  msg.textContent = "Server connection error.";
 }
}

async function loadSignal() {
 const timeframe = document.getElementById("timeframe").value;

 try {
  const response = await fetch(
   "/signal/amarclub?timeframe=" + timeframe
  );

  const data = await response.json();

  if(data.status !== "historical_analysis") {
   document.getElementById("sizeSignal").textContent = "--";
   document.getElementById("colorSignal").textContent = "--";
   document.getElementById("signalInfo").textContent =
    data.message || "More historical results needed.";
   return;
  }

  document.getElementById("sizeSignal").textContent =
   data.size_signal;

  document.getElementById("colorSignal").textContent =
   data.color_signal;

  document.getElementById("signalInfo").textContent =
   "Based on " + data.sample_size +
   " saved results. Historical tendency only.";

 } catch(error) {
  document.getElementById("signalInfo").textContent =
   "Could not connect to server.";
 }
}

async function loadAnalysis() {
 try {
  const response = await fetch("/analyze/amarclub");
  const data = await response.json();

  document.getElementById("analysis").textContent =
   JSON.stringify(data,null,2);

  if(data.status === "historical_analysis") {
   document.getElementById("bigCount").textContent =
    data.size_frequency_percent.BIG + "%";

   document.getElementById("smallCount").textContent =
    data.size_frequency_percent.SMALL + "%";

   document.getElementById("redCount").textContent =
    data.color_frequency_percent.RED + "%";

   document.getElementById("greenCount").textContent =
    data.color_frequency_percent.GREEN + "%";
  }

 } catch(error) {
  document.getElementById("analysis").textContent =
   "Analysis connection error.";
 }
}

async function loadHistory() {
 try {
  const response = await fetch("/history/amarclub");
  const data = await response.json();

  const tbody = document.getElementById("history");
  tbody.innerHTML = "";

  if(!data.history.length) {
   tbody.innerHTML =
    '<tr><td colspan="4">No results found</td></tr>';
   return;
  }

  data.history.forEach(item => {
   const tr = document.createElement("tr");

   [
    item.period,
    item.number,
    item.color,
    item.size
   ].forEach(value => {
    const td = document.createElement("td");
    td.textContent = value;
    tr.appendChild(td);
   });

   tbody.appendChild(tr);
  });

 } catch(error) {
  document.getElementById("history").textContent =
   "History connection error.";
 }
}

updateTimer();
loadHistory();
loadAnalysis();
loadSignal();

</script>

</body>
</html>
"""


# -----------------------------
# API ROUTES
# -----------------------------

@app.get("/health")
def health():
    return {"status": "running", "version": "2.0.0"}


@app.post("/results")
def add_result(data: ResultInput):

    if data.platform != PLATFORM:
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
                PLATFORM,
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

    if platform != PLATFORM:
        raise HTTPException(400, "Unknown platform")

    limit = max(1, min(limit, 500))

    return {
        "platform": PLATFORM,
        "history": get_results(limit)
    }


@app.get("/signal/{platform}")
def signal(platform: str, timeframe: str = "1m"):

    if platform != PLATFORM:
        raise HTTPException(400, "Unknown platform")

    if timeframe not in TIMEFRAMES:
        raise HTTPException(400, "Invalid timeframe")

    return generate_signal(timeframe)


@app.get("/analyze/{platform}")
def analyze(platform: str):

    if platform != PLATFORM:
        raise HTTPException(400, "Unknown platform")

    rows = get_results(100)
    total = len(rows)

    if total < 20:
        return {
            "status": "insufficient_data",
            "saved_results": total,
            "message": "Save at least 20 results for basic statistics."
        }

    numbers = Counter(r["number"] for r in rows)
    sizes = Counter(r["size"] for r in rows)
    colors = Counter()

    for r in rows:
        for color in r["color"].split(" + "):
            colors[color] += 1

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
", "color_signals.db")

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