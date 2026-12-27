import os
import sqlite3
from collections import Counter
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(
    title="Color Trading Signal Bot",
    description="Amar Club WinGo historical result analysis",
    version="2.1.0",
)

DB_NAME = os.getenv("DATABASE_PATH", "color_signals.db")
PLATFORM = "amarclub"
TIMEFRAMES = {"30s": 30, "1m": 60, "3m": 180, "5m": 300}


# -----------------------------
# RESULT RULES
# -----------------------------

def get_color(number: int) -> str:
    if number in (0, 5):
        return "VIOLET"
    if number in (1, 3, 7, 9):
        return "GREEN"
    return "RED"


def get_size(number: int) -> str:
    return "BIG" if number >= 5 else "SMALL"


# -----------------------------
# DATABASE
# -----------------------------

def init_db() -> None:
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(
            """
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
            """
        )


init_db()


class ResultInput(BaseModel):
    platform: str = "amarclub"
    period: str = Field(min_length=1, max_length=100)
    number: int = Field(ge=0, le=9)


def get_results(limit: int = 100) -> list:
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT period, number, color, size, created_at
            FROM results
            WHERE platform = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (PLATFORM, max(1, min(limit, 500))),
        ).fetchall()
    return [dict(row) for row in rows]


# -----------------------------
# HISTORICAL ANALYSIS
# -----------------------------

def generate_signal(timeframe: str) -> dict:
    rows = get_results(100)
    if len(rows) < 20:
        return {
            "status": "insufficient_data",
            "timeframe": timeframe,
            "sample_size": len(rows),
            "signal": "BAD LUCK",
            "size_signal": "BAD LUCK",
            "color_signal": "BAD LUCK",
            "message": "At least 20 saved results are needed for basic historical analysis.",
            "notice": "This app does not read Amar Club live results. No prediction is guaranteed.",
        }

    recent = rows[:30]
    size_counts = Counter(row["size"] for row in recent)
    color_counts = Counter()

    for row in recent:
        # Supports both the current VIOLET value and older RED + VIOLET /
        # GREEN + VIOLET values already stored in the database.
        for color in row["color"].split(" + "):
            color_counts[color] += 1

    big = size_counts["BIG"]
    small = size_counts["SMALL"]
    size_total = big + small

    if size_total == 0 or big == small:
        size_signal = "BAD LUCK"
        size_frequency = {"BIG": 0, "SMALL": 0}
    else:
        dominant_size = "BIG" if big > small else "SMALL"
        dominant_count = max(big, small)
        dominant_share = dominant_count / size_total
        size_signal = dominant_size if dominant_share >= 0.55 else "BAD LUCK"
        size_frequency = {
            "BIG": round(big * 100 / size_total, 2),
            "SMALL": round(small * 100 / size_total, 2),
        }

    color_total = sum(color_counts.values())
    color_values = {
        "RED": color_counts["RED"],
        "GREEN": color_counts["GREEN"],
        "VIOLET": color_counts["VIOLET"],
    }
    if color_total == 0:
        color_signal = "BAD LUCK"
        color_frequency = {"RED": 0, "GREEN": 0, "VIOLET": 0}
    else:
        top_color = max(color_values, key=color_values.get)
        top_share = color_values[top_color] / color_total
        color_signal = top_color if top_share >= 0.45 else "BAD LUCK"
        color_frequency = {
            key: round(value * 100 / color_total, 2)
            for key, value in color_values.items()
        }

    return {
        "status": "historical_analysis",
        "timeframe": timeframe,
        "sample_size": len(recent),
        "signal": size_signal,
        "size_signal": size_signal,
        "color_signal": color_signal,
        "size_frequency_percent": size_frequency,
        "color_frequency_percent": color_frequency,
        "notice": "Historical frequency only. It is not a live prediction or a guarantee of future results.",
    }


# -----------------------------
# DASHBOARD
# -----------------------------

@app.get("/", response_class=HTMLResponse)
def home():
    return r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Color Trading Signal Bot</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#080f1c;color:#f5f8ff;font-family:Arial,sans-serif}
header{background:#101d30;padding:20px 14px;text-align:center;border-bottom:1px solid #24364c}
header h1{color:#00e88b;margin:0;font-size:23px}
header p{color:#91a7c0;font-size:12px;margin-bottom:0}
.container{max-width:850px;margin:auto;padding:15px}
.card{background:#132238;border:1px solid #243b55;border-radius:15px;padding:18px;margin-bottom:16px}
h2{font-size:18px;margin-top:0;color:#e9f4ff}
.muted{color:#9aacc2;font-size:12px}
select,input{width:100%;padding:13px;border-radius:9px;border:1px solid #344a64;background:#091526;color:white;margin:7px 0;font-size:15px}
button{width:100%;padding:13px;border:0;border-radius:9px;background:#00dc82;color:#07170f;font-size:15px;font-weight:bold;margin-top:8px;cursor:pointer}
button.secondary{background:#263c58;color:white}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.stat{background:#0a1728;padding:15px;border-radius:10px;text-align:center;border:1px solid #253d57}
.stat strong{display:block;font-size:22px;margin-top:8px}
.signal{text-align:center;padding:22px 10px;background:#09182a;border-radius:12px;border:1px solid #29415b;margin-top:12px}
.signal strong{display:block;font-size:30px;margin:8px;color:#00ed91}
.signal .color{color:#ffd36b}
pre{white-space:pre-wrap;word-break:break-word;color:#b7d4ed;font-size:12px}
table{width:100%;border-collapse:collapse;font-size:12px}
td,th{padding:10px 5px;text-align:center;border-bottom:1px solid #30435a}
footer{text-align:center;padding:20px;color:#8298b1;font-size:11px}
@media(max-width:420px){.grid{grid-template-columns:1fr 1fr}header h1{font-size:20px}}
</style>
</head>
<body>
<header>
<h1>COLOR TRADING BOT</h1>
<p>AMAR CLUB WINGO — HISTORICAL ANALYSIS</p>
</header>
<div class="container">
<div class="card">
<h2>Signal Dashboard</h2>
<p class="muted">Analysis of results entered manually below</p>
<label for="timeframe">Choose Timeframe</label>
<select id="timeframe" onchange="updateTimer();loadSignal()">
<option value="30s">30 Seconds</option>
<option value="1m">1 Minute</option>
<option value="3m">3 Minutes</option>
<option value="5m">5 Minutes</option>
</select>
<div class="grid">
<div class="stat"><span class="muted">COUNTDOWN</span><strong id="timer">00:30</strong></div>
<div class="stat"><span class="muted">PLATFORM</span><strong style="font-size:17px">AMAR CLUB</strong></div>
</div>
<button onclick="loadSignal()">ANALYZE SIGNAL</button>
<div class="signal">
<p class="muted">BIG / SMALL INDICATION</p>
<strong id="sizeSignal">--</strong>
<p class="muted">COLOR INDICATION</p>
<strong class="color" id="colorSignal">--</strong>
<p class="muted" id="signalInfo">Save at least 20 results to start basic analysis.</p>
</div>
</div>

<div class="card">
<h2>Result Entry</h2>
<input id="period" placeholder="Enter Round / Period Number">
<input id="number" type="number" min="0" max="9" inputmode="numeric" placeholder="Enter Result Number (0-9)">
<button onclick="saveResult()">SAVE RESULT</button>
<p id="message" class="muted"></p>
</div>

<div class="card">
<h2>Statistical Analysis</h2>
<div class="grid">
<div class="stat"><span class="muted">BIG</span><strong id="bigCount">--</strong></div>
<div class="stat"><span class="muted">SMALL</span><strong id="smallCount">--</strong></div>
<div class="stat"><span class="muted">RED</span><strong id="redCount">--</strong></div>
<div class="stat"><span class="muted">GREEN</span><strong id="greenCount">--</strong></div>
</div>
<button class="secondary" onclick="loadAnalysis()">REFRESH ANALYSIS</button>
<pre id="analysis"></pre>
</div>

<div class="card">
<h2>Previous Results</h2>
<button class="secondary" onclick="loadHistory()">VIEW HISTORY</button>
<div style="overflow-x:auto">
<table>
<thead><tr><th>Round</th><th>Number</th><th>Color</th><th>Size</th></tr></thead>
<tbody id="history"><tr><td colspan="4">No results loaded</td></tr></tbody>
</table>
</div>
</div>
<footer>
AMAR CLUB COLOR ANALYSIS PLATFORM<br>
Manual result entry only. No live Amar Club connection or guaranteed predictions.
</footer>
</div>
<script>
let timerInterval=null;
function timeframeSeconds(){
 const value=document.getElementById("timeframe").value;
 return {"30s":30,"1m":60,"3m":180,"5m":300}[value] || 30;
}
function updateTimer(){
 if(timerInterval) clearInterval(timerInterval);
 function tick(){
  const duration=timeframeSeconds();
  const now=Math.floor(Date.now()/1000);
  const remaining=duration-(now%duration);
  const m=Math.floor(remaining/60),s=remaining%60;
  document.getElementById("timer").textContent=
   String(m).padStart(2,"0")+":"+String(s).padStart(2,"0");
 }
 tick();timerInterval=setInterval(tick,1000);
}
async function saveResult(){
 const period=document.getElementById("period").value.trim();
 const raw=document.getElementById("number").value;
 const number=Number(raw),msg=document.getElementById("message");
 if(!period||raw===""||!Number.isInteger(number)||number<0||number>9){
  msg.textContent="Enter a period and a result from 0 to 9.";return;
 }
 try{
  const response=await fetch("/results",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({platform:"amarclub",period:period,number:number})});
  const data=await response.json();
  if(!response.ok){msg.textContent=data.detail||"Save failed";return;}
  msg.textContent="Saved: "+data.color+" / "+data.size;
  document.getElementById("number").value="";
  await loadHistory();await loadAnalysis();await loadSignal();
 }catch(error){msg.textContent="Server connection error.";}
}
async function loadSignal(){
 const timeframe=document.getElementById("timeframe").value;
 try{
  const response=await fetch("/signal/amarclub?timeframe="+encodeURIComponent(timeframe));
  const data=await response.json();
  document.getElementById("sizeSignal").textContent=data.size_signal||"--";
  document.getElementById("colorSignal").textContent=data.color_signal||"--";
  document.getElementById("signalInfo").textContent=
   data.status==="historical_analysis"
   ? "Based on "+data.sample_size+" saved results. Historical frequency only."
   : (data.message||"No analysis available.");
 }catch(error){document.getElementById("signalInfo").textContent="Could not connect to server.";}
}
async function loadAnalysis(){
 try{
  const response=await fetch("/analyze/amarclub");
  const data=await response.json();
  document.getElementById("analysis").textContent=JSON.stringify(data,null,2);
  if(data.status==="historical_analysis"){
   const s=data.size_frequency_percent||{},c=data.color_frequency_percent||{};
   document.getElementById("bigCount").textContent=(s.BIG??"--")+"%";
   document.getElementById("smallCount").textContent=(s.SMALL??"--")+"%";
   document.getElementById("redCount").textContent=(c.RED??"--")+"%";
   document.getElementById("greenCount").textContent=(c.GREEN??"--")+"%";
  }else{
   ["bigCount","smallCount","redCount","greenCount"].forEach(id=>document.getElementById(id).textContent="--");
  }
 }catch(error){document.getElementById("analysis").textContent="Analysis connection error.";}
}
async function loadHistory(){
 try{
  const response=await fetch("/history/amarclub");
  const data=await response.json(),tbody=document.getElementById("history");
  tbody.innerHTML="";
  if(!data.history||!data.history.length){tbody.innerHTML='<tr><td colspan="4">No results found</td></tr>';return;}
  data.history.forEach(item=>{
   const tr=document.createElement("tr");
   [item.period,item.number,item.color,item.size].forEach(value=>{
    const td=document.createElement("td");td.textContent=value;tr.appendChild(td);
   });
   tbody.appendChild(tr);
  });
 }catch(error){document.getElementById("history").innerHTML='<tr><td colspan="4">History connection error.</td></tr>';}
}
updateTimer();loadHistory();loadAnalysis();loadSignal();
</script>
</body>
</html>
"""


# -----------------------------
# API ROUTES
# -----------------------------

@app.get("/health")
def health():
    return {"status": "running", "version": "2.1.0"}


@app.post("/results")
def add_result(data: ResultInput):
    if data.platform != PLATFORM:
        raise HTTPException(status_code=400, detail="Unknown platform")

    color = get_color(data.number)
    size = get_size(data.number)

    try:
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute(
                """
                INSERT INTO results
                (platform, period, number, color, size, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    PLATFORM,
                    data.period.strip(),
                    data.number,
                    color,
                    size,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Period already saved")

    return {
        "message": "Result saved",
        "period": data.period.strip(),
        "number": data.number,
        "color": color,
        "size": size,
    }


@app.get("/history/{platform}")
def history(platform: str, limit: int = Query(default=50, ge=1, le=500)):
    if platform != PLATFORM:
        raise HTTPException(status_code=400, detail="Unknown platform")
    return {"platform": PLATFORM, "history": get_results(limit)}


@app.get("/signal/{platform}")
def signal(platform: str, timeframe: str = "1m"):
    if platform != PLATFORM:
        raise HTTPException(status_code=400, detail="Unknown platform")
    if timeframe not in TIMEFRAMES:
        raise HTTPException(status_code=400, detail="Invalid timeframe")
    return generate_signal(timeframe)


@app.get("/analyze/{platform}")
def analyze(platform: str):
    if platform != PLATFORM:
        raise HTTPException(status_code=400, detail="Unknown platform")

    rows = get_results(100)
    total = len(rows)
    if total < 20:
        return {
            "status": "insufficient_data",
            "saved_results": total,
            "message": "Save at least 20 results for basic statistics.",
        }

    numbers = Counter(row["number"] for row in rows)
    sizes = Counter(row["size"] for row in rows)
    colors = Counter()
    for row in rows:
        for color in row["color"].split(" + "):
            colors[color] += 1

    color_total = sum(colors.values()) or 1
    return {
        "status": "historical_analysis",
        "sample_size": total,
        "number_frequency_percent": {
            str(number): round(numbers[number] * 100 / total, 2)
            for number in range(10)
        },
        "color_frequency_percent": {
            color: round(colors[color] * 100 / color_total, 2)
            for color in ("RED", "GREEN", "VIOLET")
        },
        "size_frequency_percent": {
            size: round(sizes[size] * 100 / total, 2)
            for size in ("BIG", "SMALL")
        },
        "notice": "Past frequency does not guarantee future results.",
    }
