import os
import json
import sqlite3
import pandas as pd
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from datetime import datetime
from collections import deque
from pydantic import BaseModel

from agents import MarketingAgent, SalesAgent, ProductAgent, StrategyAgent

def auto_analyze():

    if not live_store["icp"]:
        return

    if len(live_store["leads"]) < 5:
        return

    if len(live_store["deals"]) < 3:
        return

    if len(live_store["users"]) < 5:
        return

    try:

        mkt_result = MarketingAgent(
            pd.DataFrame(live_store["leads"]),
            live_store["icp"]
        ).analyze()

        sales_result = SalesAgent(
            pd.DataFrame(live_store["deals"]),
            live_store["icp"]
        ).analyze()

        prod_result = ProductAgent(
            pd.DataFrame(live_store["users"]),
            live_store["icp"]
        ).analyze()

        strategy = StrategyAgent(
            mkt_result,
            sales_result,
            prod_result,
            live_store["icp"],
            ""
        )

        live_store["last_analysis"] = strategy.run_full_analysis()

        live_store["last_analysis"]["analyzed_at"] = datetime.now().isoformat()

        save_analysis(live_store["last_analysis"])

        print("ICP Drift Analysis Complete")

    except Exception as e:
        print("Analysis error:", e)


load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

app = FastAPI(title="ICP Alignment System — n8n Webhook Mode", version="4.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_ngrok_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["ngrok-skip-browser-warning"] = "true"
    return response

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
DB_PATH = "icp_data.db"

# ─────────────────────────────────────────────────────────────
# PYDANTIC MODELS
# ─────────────────────────────────────────────────────────────

class ICPModel(BaseModel):
    company_size: str
    industry: str
    region: str
    budget_range: str
    use_case: str


class SimulateModel(BaseModel):
    type: str = "lead"
    company_name: str = ""
    company_size: str = "small"
    industry: str = "saas"
    region: str = "north_america"
    budget_range: str = "low"
    use_case: str = "automation"
    deal_value: float = 5000
    deal_status: str = "won"
    converted: int = 0
    sessions: int = 5
    features: int = 3
    churned: int = 0
    plan: str = "free"
    score: int = 50


# ─────────────────────────────────────────────────────────────
# DATABASE SETUP
# ─────────────────────────────────────────────────────────────

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id TEXT, company_name TEXT, company_size TEXT,
            industry TEXT, region TEXT, budget_range TEXT,
            lead_source TEXT, week INTEGER, converted INTEGER,
            campaign_id TEXT, score INTEGER, received_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS deals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            deal_id TEXT, company_name TEXT, company_size TEXT,
            industry TEXT, region TEXT, budget_range TEXT,
            use_case TEXT, deal_value REAL, deal_status TEXT,
            week INTEGER, sales_rep TEXT, received_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT UNIQUE, company_name TEXT, company_size TEXT,
            industry TEXT, region TEXT, use_case TEXT,
            sessions_per_week INTEGER, features_used INTEGER,
            week INTEGER, churned INTEGER, plan TEXT, received_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS icp_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_size TEXT, industry TEXT, region TEXT,
            budget_range TEXT, use_case TEXT, saved_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS analysis_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            overall_score REAL, status TEXT, risk TEXT,
            marketing_score REAL, sales_score REAL, product_score REAL,
            root_cause TEXT, analyzed_at TEXT
        )
    """)

    conn.commit()
    conn.close()
    print("Database initialized!")


def save_lead(lead):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO leads (lead_id,company_name,company_size,industry,region,
        budget_range,lead_source,week,converted,campaign_id,score,received_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, (lead["lead_id"], lead["company_name"], lead["company_size"],
          lead["industry"], lead["region"], lead["budget_range"],
          lead["lead_source"], lead["week"], lead["converted"],
          lead["campaign_id"], lead["score"], lead["received_at"]))
    conn.commit()
    conn.close()


def save_deal(deal):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO deals (deal_id,company_name,company_size,industry,region,
        budget_range,use_case,deal_value,deal_status,week,sales_rep,received_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, (deal["deal_id"], deal["company_name"], deal["company_size"],
          deal["industry"], deal["region"], deal["budget_range"],
          deal["use_case"], deal["deal_value"], deal["deal_status"],
          deal["week"], deal["sales_rep"], deal["received_at"]))
    conn.commit()
    conn.close()


def save_user(user):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT OR REPLACE INTO users (user_id,company_name,company_size,industry,
        region,use_case,sessions_per_week,features_used,week,churned,plan,received_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, (user["user_id"], user["company_name"], user["company_size"],
          user["industry"], user["region"], user["use_case"],
          user["sessions_per_week"], user["features_used"],
          user["week"], user["churned"], user["plan"], user["received_at"]))
    conn.commit()
    conn.close()


def save_icp(icp):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO icp_config (company_size,industry,region,budget_range,use_case,saved_at)
        VALUES (?,?,?,?,?,?)
    """, (icp["company_size"], icp["industry"], icp["region"],
          icp["budget_range"], icp["use_case"], datetime.now().isoformat()))
    conn.commit()
    conn.close()


def save_analysis(result):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    alignment = result.get("alignment", {})
    scores = alignment.get("scores", {})
    c.execute("""
        INSERT INTO analysis_results
        (overall_score,status,risk,marketing_score,sales_score,product_score,root_cause,analyzed_at)
        VALUES (?,?,?,?,?,?,?,?)
    """, (alignment.get("overall", 0), alignment.get("status", ""),
          alignment.get("risk", ""), scores.get("marketing", 0),
          scores.get("sales", 0), scores.get("product", 0),
          result.get("root_cause", "")[:500], result.get("analyzed_at", "")))
    conn.commit()
    conn.close()


def load_from_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    leads = [dict(r) for r in c.execute("SELECT * FROM leads ORDER BY id DESC LIMIT 500").fetchall()]
    deals = [dict(r) for r in c.execute("SELECT * FROM deals ORDER BY id DESC LIMIT 500").fetchall()]
    users = [dict(r) for r in c.execute("SELECT * FROM users ORDER BY id DESC LIMIT 500").fetchall()]
    icp_row = c.execute("SELECT * FROM icp_config ORDER BY id DESC LIMIT 1").fetchone()

    conn.close()

    live_store["leads"] = leads
    live_store["deals"] = deals
    live_store["users"] = users
    if icp_row:
        live_store["icp"] = {
            "company_size": icp_row["company_size"],
            "industry":     icp_row["industry"],
            "region":       icp_row["region"],
            "budget_range": icp_row["budget_range"],
            "use_case":     icp_row["use_case"]
        }
    print(f"Loaded from DB: {len(leads)} leads, {len(deals)} deals, {len(users)} users")


# ─────────────────────────────────────────────────────────────
# IN-MEMORY STORE + EVENT LOG
# ─────────────────────────────────────────────────────────────

live_store = {
    "leads":         [],
    "deals":         [],
    "users":         [],
    "icp":           None,
    "last_analysis": None,
    "event_log":     deque(maxlen=50),
}


# ─────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────

def map_employees(val):
    try:    n = int(str(val or 0).replace(",", ""))
    except: return "small"
    return "small" if n <= 50 else "medium" if n <= 500 else "enterprise"


def map_industry(val):
    v = str(val or "").lower()
    if any(k in v for k in ["software", "saas", "tech"]): return "saas"
    if any(k in v for k in ["retail", "ecommerce"]):      return "ecommerce"
    if any(k in v for k in ["finance", "fintech"]):       return "fintech"
    if any(k in v for k in ["health", "medical"]):        return "healthtech"
    return "saas"


def map_country(val):
    v = str(val or "").lower()
    if any(k in v for k in ["us", "usa", "canada", "united states"]): return "north_america"
    if any(k in v for k in ["uk", "germany", "france"]):              return "europe"
    if any(k in v for k in ["india", "china", "japan"]):              return "asia"
    if any(k in v for k in ["brazil", "mexico"]):                     return "latam"
    return "north_america"


def map_amount(val):
    try:    a = float(val or 0)
    except: return "low"
    return "low" if a < 10000 else "medium" if a < 50000 else "high"


def map_stage(stage):
    s = str(stage or "").lower()
    if "won"  in s: return "won"
    if "lost" in s: return "lost"
    return "pending"


def get_week():
    return datetime.now().isocalendar()[1] % 8 or 8


def log_event(event_type, data):
    live_store["event_log"].appendleft({
        "type":        event_type,
        "received_at": datetime.now().isoformat(),
        "summary":     str(data)[:100]
    })


# ─────────────────────────────────────────────────────────────
# AUTO ANALYZE
# ─────────────────────────────────────────────────────────────

def auto_analyze():
    if not live_store["icp"]: return
    if not live_store["leads"] or not live_store["deals"] or not live_store["users"]: return
    if not GEMINI_API_KEY: return
    try:
        mkt_result   = MarketingAgent(pd.DataFrame(live_store["leads"]), live_store["icp"]).analyze()
        sales_result = SalesAgent(pd.DataFrame(live_store["deals"]),     live_store["icp"]).analyze()
        prod_result  = ProductAgent(pd.DataFrame(live_store["users"]),   live_store["icp"]).analyze()
        strategy = StrategyAgent(mkt_result, sales_result, prod_result, live_store["icp"], GROQ_API_KEY)
        live_store["last_analysis"] = strategy.run_full_analysis()
        live_store["last_analysis"]["analyzed_at"] = datetime.now().isoformat()
        live_store["last_analysis"]["total_events"] = {
            "leads": len(live_store["leads"]),
            "deals": len(live_store["deals"]),
            "users": len(live_store["users"]),
        }
        save_analysis(live_store["last_analysis"])
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Auto-analysis complete! Score: {live_store['last_analysis']['alignment']['overall']}%")
    except Exception as e:
        print(f"Auto-analysis error: {e}")


# ─────────────────────────────────────────────────────────────
# STARTUP
# ─────────────────────────────────────────────────────────────

@app.on_event("startup")
def startup():
    init_db()
    load_from_db()
    print("ICP Alignment System started — n8n webhook mode")


# ─────────────────────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"status": "ICP Alignment System v4 — n8n Webhook Mode", "version": "4.0"}


@app.get("/form")
def get_form():
    return FileResponse("data_entry_form.html")


@app.post("/icp")
def set_icp(icp: ICPModel):
    live_store["icp"] = icp.dict()
    save_icp(live_store["icp"])
    return {"message": "ICP saved!", "icp": live_store["icp"]}


@app.get("/icp")
def get_icp():
    if not live_store["icp"]:
        raise HTTPException(404, "ICP not set. POST /icp first.")
    return live_store["icp"]


@app.get("/status")
def get_status():
    return {
        "leads_received":  len(live_store["leads"]),
        "deals_received":  len(live_store["deals"]),
        "users_received":  len(live_store["users"]),
        "icp_set":         live_store["icp"] is not None,
        "last_analyzed":   live_store["last_analysis"]["analyzed_at"] if live_store["last_analysis"] else None,
        "ready":           all([live_store["leads"], live_store["deals"], live_store["users"], live_store["icp"]]),
        "db_path":         os.path.abspath(DB_PATH)
    }


@app.get("/analyze")
def get_analysis():
    if live_store["last_analysis"]:
        return live_store["last_analysis"]
    raise HTTPException(400, "No analysis yet. Send webhook events first.")


@app.get("/events")
def get_events():
    return {
        "last_50_events": list(live_store["event_log"]),
        "totals": {
            "leads": len(live_store["leads"]),
            "deals": len(live_store["deals"]),
            "users": len(live_store["users"]),
        }
    }


@app.get("/history")
def get_history():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    rows = [dict(r) for r in c.execute(
        "SELECT * FROM analysis_results ORDER BY id DESC LIMIT 20"
    ).fetchall()]
    conn.close()
    return {"history": rows}


@app.delete("/reset")
def reset_data():
    live_store["leads"].clear()
    live_store["deals"].clear()
    live_store["users"].clear()
    live_store["last_analysis"] = None
    live_store["event_log"].clear()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM leads")
    conn.execute("DELETE FROM deals")
    conn.execute("DELETE FROM users")
    conn.execute("DELETE FROM analysis_results")
    conn.commit()
    conn.close()
    return {"message": "All data cleared from memory and database!"}


@app.post("/simulate")
async def simulate_scenario(request: Request):
    body = await request.json()
    scenario = body.get("scenario", "")
    
    if not scenario:
        raise HTTPException(400, "Scenario is required")
    
    if not live_store["last_analysis"]:
        raise HTTPException(400, "No analysis available. Run analysis first.")
    
    try:
        strategy = StrategyAgent(
            live_store["last_analysis"]["agent_results"]["marketing"],
            live_store["last_analysis"]["agent_results"]["sales"],
            live_store["last_analysis"]["agent_results"]["product"],
            live_store["icp"],
            GROQ_API_KEY
        )
        
        prediction = strategy.simulate_scenario(scenario, live_store["last_analysis"]["alignment"])
        
        return {
            "scenario": scenario,
            "prediction": prediction,
            "current_alignment": live_store["last_analysis"]["alignment"]
        }
    except Exception as e:
        raise HTTPException(500, f"Simulation error: {str(e)}")


@app.get("/trend-analysis")
async def get_trend_analysis():
    if not live_store["last_analysis"]:
        raise HTTPException(400, "No analysis available. Run analysis first.")
    
    try:
        strategy = StrategyAgent(
            live_store["last_analysis"]["agent_results"]["marketing"],
            live_store["last_analysis"]["agent_results"]["sales"],
            live_store["last_analysis"]["agent_results"]["product"],
            live_store["icp"],
            GROQ_API_KEY
        )
        
        prompt = f"""
You are a senior data analyst. Perform deep trend analysis:

📊 WEEKLY TRENDS:
Marketing: {live_store['last_analysis']['agent_results']['marketing'].get('weekly_trend', [])}
Sales: {live_store['last_analysis']['agent_results']['sales'].get('weekly_trend', [])}
Product: {live_store['last_analysis']['agent_results']['product'].get('weekly_trend', [])}

🎯 CURRENT ALIGNMENT:
• Marketing: {live_store['last_analysis']['alignment']['scores']['marketing']}%
• Sales: {live_store['last_analysis']['alignment']['scores']['sales']}%
• Product: {live_store['last_analysis']['alignment']['scores']['product']}%
• Overall: {live_store['last_analysis']['alignment']['overall']}% ({live_store['last_analysis']['alignment']['status']})

🔍 PROVIDE STRUCTURED ANALYSIS:

**📉 TREND ANALYSIS:**
• Marketing Trend: [Increasing/Decreasing/Stable - X% change]
• Sales Trend: [Increasing/Decreasing/Stable - X% change]
• Product Trend: [Increasing/Decreasing/Stable - X% change]
• Overall Direction: [Summary]

**🕵️ HIDDEN PATTERNS:**
• [Pattern 1: Cross-agent correlation]
• [Pattern 2: Timing/seasonality insight]
• [Pattern 3: Leading indicator]

**🔮 4-WEEK PREDICTION:**
• Week 1: [Expected alignment %]
• Week 2: [Expected alignment %]
• Week 3: [Expected alignment %]
• Week 4: [Expected alignment %]
• Confidence Level: [High/Medium/Low]

**⚠️ RISK ALERTS:**
• [Critical risk 1]
• [Critical risk 2]

**🛠️ STRATEGIC ACTIONS:**
1. [Immediate action - this week]
2. [Short-term action - next 2 weeks]
3. [Long-term action - next month]

**🎯 SUCCESS METRICS:**
[How to measure if actions are working]

Be specific with numbers and timelines. Max 350 words.
"""
        
        analysis = strategy._call_groq(prompt)
        
        return {
            "analysis": analysis,
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(500, f"Trend analysis error: {str(e)}")


# ─────────────────────────────────────────────────────────────
# PRODUCT WEBHOOK
# ─────────────────────────────────────────────────────────────

@app.post("/webhook/product")
async def product_webhook(request: Request, background_tasks: BackgroundTasks):
    body = await request.body()
    if not body or len(body.strip()) == 0:
        return {"received": False, "note": "empty body"}
    try:
        event = json.loads(body)
    except Exception:
        return {"received": False, "note": "invalid json"}

    user = {
        "user_id":           event.get("user_id", f"USR-{len(live_store['users'])}"),
        "company_name":      event.get("company", "Unknown"),
        "company_size":      event.get("company_size", map_employees(event.get("employees", 0))),
        "industry":          map_industry(event.get("industry", "")),
        "region":            map_country(event.get("country", "")),
        "use_case":          event.get("use_case", "automation"),
        "sessions_per_week": int(event.get("sessions", 1)),
        "features_used":     int(event.get("features", 1)),
        "week":              get_week(),
        "churned":           int(event.get("churned", 0)),
        "plan":              event.get("plan", "free"),
        "received_at":       datetime.now().isoformat()
    }
    existing = next((i for i, u in enumerate(live_store["users"]) if u["user_id"] == user["user_id"]), None)
    if existing is not None:
        live_store["users"][existing] = user
    else:
        live_store["users"].append(user)
    save_user(user)
    log_event("PRODUCT_EVENT", user)
    background_tasks.add_task(auto_analyze)
    return {"received": True, "total_users": len(live_store["users"])}


# ─────────────────────────────────────────────────────────────
# N8N WEBHOOK  ← main entry point for n8n
# ─────────────────────────────────────────────────────────────

@app.post("/webhook/simulate")
async def simulate_webhook_event(data: SimulateModel, background_tasks: BackgroundTasks):

    event_type = data.type.replace("=", "")
    d = {k: (v.replace("=", "") if isinstance(v, str) else v) for k, v in data.dict().items()}
    now = datetime.now().isoformat()

    if event_type == "lead":
        lead = {
            "lead_id":     f"N8N-{len(live_store['leads'])+1}",
            "company_name": d["company_name"],
            "company_size": d["company_size"],
            "industry":     d["industry"],
            "region":       d["region"],
            "budget_range": d["budget_range"],
            "lead_source":  "n8n",
            "week":         get_week(),
            "converted":    0,
            "campaign_id":  "n8n_workflow",
            "score":        d["score"],
            "received_at":  now
        }
        live_store["leads"].append(lead)
        save_lead(lead)
        log_event("N8N_LEAD", lead)

    elif event_type == "deal":
        deal = {
            "deal_id":      f"N8N-DEAL-{len(live_store['deals'])+1}",
            "company_name": d["company_name"],
            "company_size": d["company_size"],
            "industry":     d["industry"],
            "region":       d["region"],
            "budget_range": d["budget_range"],
            "use_case":     d["use_case"],
            "deal_value":   d["deal_value"],
            "deal_status":  d["deal_status"],
            "week":         get_week(),
            "sales_rep":    "n8n",
            "received_at":  now
        }
        live_store["deals"].append(deal)
        save_deal(deal)
        log_event("N8N_DEAL", deal)

    elif event_type == "user":
        user = {
            "user_id":           f"N8N-USR-{len(live_store['users'])+1}",
            "company_name":      d["company_name"],
            "company_size":      d["company_size"],
            "industry":          d["industry"],
            "region":            d["region"],
            "use_case":          d["use_case"],
            "sessions_per_week": d["sessions"],
            "features_used":     d["features"],
            "week":              get_week(),
            "churned":           d["churned"],
            "plan":              d["plan"],
            "received_at":       now
        }
        live_store["users"].append(user)
        save_user(user)
        log_event("N8N_USER", user)

    background_tasks.add_task(auto_analyze)

    return {
        "message": f"{event_type} received from n8n!",
        "lead_source": "n8n",
        "total_leads": len(live_store["leads"]),
        "total_deals": len(live_store["deals"]),
        "total_users": len(live_store["users"])
    }
