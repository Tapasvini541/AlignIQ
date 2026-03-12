import sqlite3
from datetime import datetime

DB_PATH = "icp_data.db"

# Map company name keywords to realistic data
COMPANY_DATA = {
    "easy-peasy":      {"size":"small",      "industry":"saas",      "region":"north_america", "budget":"low"},
    "marky":           {"size":"small",      "industry":"saas",      "region":"north_america", "budget":"low"},
    "geeksforgeeks":   {"size":"medium",     "industry":"saas",      "region":"asia",          "budget":"medium"},
    "hubspot":         {"size":"enterprise", "industry":"saas",      "region":"north_america", "budget":"high"},
    "kamariah":        {"size":"small",      "industry":"saas",      "region":"asia",          "budget":"low"},
    "nidhi":           {"size":"small",      "industry":"saas",      "region":"asia",          "budget":"low"},
    "presentations":   {"size":"small",      "industry":"saas",      "region":"north_america", "budget":"low"},
    "kim":             {"size":"small",      "industry":"saas",      "region":"north_america", "budget":"low"},
    "resume":          {"size":"small",      "industry":"saas",      "region":"north_america", "budget":"low"},
    "resume worded":   {"size":"small",      "industry":"saas",      "region":"north_america", "budget":"low"},
    "napkin":          {"size":"small",      "industry":"saas",      "region":"north_america", "budget":"low"},
    "aicte":           {"size":"enterprise", "industry":"saas",      "region":"asia",          "budget":"medium"},
    "innovate intern": {"size":"small",      "industry":"saas",      "region":"asia",          "budget":"low"},
    "desis":           {"size":"small",      "industry":"saas",      "region":"asia",          "budget":"low"},
    "d.e. shaw":       {"size":"enterprise", "industry":"fintech",   "region":"north_america", "budget":"high"},
    "shaw":            {"size":"enterprise", "industry":"fintech",   "region":"north_america", "budget":"high"},
    "cit":             {"size":"medium",     "industry":"saas",      "region":"asia",          "budget":"low"},
}

def get_info(company_name):
    name_lower = str(company_name or "").lower()
    for key, info in COMPANY_DATA.items():
        if key in name_lower:
            return info
    return {"size":"small","industry":"saas","region":"north_america","budget":"low"}

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# Get all leads
leads = c.execute("SELECT id, company_name FROM leads").fetchall()
print(f"Updating {len(leads)} leads...\n")

updated = 0
for lead_id, company_name in leads:
    info = get_info(company_name)
    c.execute("""
        UPDATE leads 
        SET company_size=?, industry=?, region=?, budget_range=?
        WHERE id=?
    """, (info["size"], info["industry"], info["region"], info["budget"], lead_id))
    updated += 1
    print(f"  ✅ {str(company_name):<35} → {info['size']:<12} | {info['industry']:<12} | {info['region']}")

conn.commit()
conn.close()
print(f"\n✅ Updated {updated} leads with realistic data!")
print("Now restart server and run GET /analyze!")
