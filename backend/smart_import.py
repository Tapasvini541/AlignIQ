import requests
import sqlite3
from datetime import datetime

HUBSPOT_API_KEY = "your_api_key"
DB_PATH = "icp_data.db"

HEADERS = {
    "Authorization": f"Bearer {HUBSPOT_API_KEY}",
    "Content-Type": "application/json"
}

# Smart domain → company info mapping
DOMAIN_MAP = {
    "easy-peasy.ai":          {"company": "Easy-Peasy AI",        "industry": "saas",       "size": "small",      "region": "north_america", "budget": "low"},
    "geeksforgeeks.org":      {"company": "GeeksForGeeks",         "industry": "saas",       "size": "medium",     "region": "asia",          "budget": "medium"},
    "innovateintern.com":     {"company": "Innovate Intern",       "industry": "saas",       "size": "small",      "region": "asia",          "budget": "low"},
    "aicte-india.org":        {"company": "AICTE India",           "industry": "saas",       "size": "enterprise", "region": "asia",          "budget": "medium"},
    "desis-ascend-educare":   {"company": "DESIS Ascend Educare",  "industry": "saas",       "size": "small",      "region": "asia",          "budget": "low"},
    "presentations.ai":       {"company": "Presentations AI",      "industry": "saas",       "size": "small",      "region": "north_america", "budget": "low"},
    "resumeworded.com":       {"company": "Resume Worded",         "industry": "saas",       "size": "small",      "region": "north_america", "budget": "low"},
    "hubspot.com":            {"company": "HubSpot",               "industry": "saas",       "size": "enterprise", "region": "north_america", "budget": "high"},
    "cit.edu.in":             {"company": "CIT College",           "industry": "saas",       "size": "medium",     "region": "asia",          "budget": "low"},
    "gmail.com":              {"company": "Individual",            "industry": "saas",       "size": "small",      "region": "north_america", "budget": "low"},
    "d-e-shaw.com":           {"company": "D.E. Shaw",             "industry": "fintech",    "size": "enterprise", "region": "north_america", "budget": "high"},
    "shaw.com":               {"company": "D.E. Shaw",             "industry": "fintech",    "size": "enterprise", "region": "north_america", "budget": "high"},
}

def get_domain(email):
    if not email: return ""
    return email.split("@")[-1].lower() if "@" in email else ""

def get_info_from_domain(email):
    domain = get_domain(email)
    # exact match
    if domain in DOMAIN_MAP:
        return DOMAIN_MAP[domain]
    # partial match
    for key, info in DOMAIN_MAP.items():
        if key in domain or domain in key:
            return info
    # default
    return {"company": domain.split(".")[0].title() if domain else "Unknown",
            "industry": "saas", "size": "small",
            "region": "north_america", "budget": "low"}

def get_week():
    return datetime.now().isocalendar()[1] % 8 or 8

def run():
    print("Fetching HubSpot contacts...")
    url = "https://api.hubapi.com/crm/v3/objects/contacts"
    params = {
        "limit": 100,
        "properties": "firstname,lastname,email,company,industry,country,num_employees,annualrevenue,hs_lead_source"
    }
    res = requests.get(url, headers=HEADERS, params=params)
    if res.status_code != 200:
        print(f"Error: {res.status_code} {res.text}")
        return

    contacts = res.json().get("results", [])
    print(f"Found {len(contacts)} contacts!\n")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    imported = 0
    skipped = 0

    for contact in contacts:
        props = contact.get("properties", {})
        lead_id = f"HS-{contact['id']}"

        # Skip if already in DB
        if c.execute("SELECT id FROM leads WHERE lead_id=?", (lead_id,)).fetchone():
            skipped += 1
            continue

        email = props.get("email", "")
        info = get_info_from_domain(email)

        # Use HubSpot data if available, else use smart mapping
        company_name = props.get("company") or info["company"]
        industry     = info["industry"]
        region       = info["region"]
        company_size = info["size"]
        budget_range = info["budget"]

        # Override with actual HubSpot data if present
        if props.get("num_employees"):
            try:
                n = int(str(props["num_employees"]).replace(",",""))
                company_size = "small" if n<=50 else "medium" if n<=500 else "enterprise"
            except: pass

        lead = {
            "lead_id":      lead_id,
            "company_name": company_name,
            "company_size": company_size,
            "industry":     industry,
            "region":       region,
            "budget_range": budget_range,
            "lead_source":  "hubspot",
            "week":         get_week(),
            "converted":    0,
            "campaign_id":  "hubspot_smart_import",
            "score":        65,
            "received_at":  datetime.now().isoformat()
        }

        c.execute("""
            INSERT INTO leads (lead_id,company_name,company_size,industry,region,
            budget_range,lead_source,week,converted,campaign_id,score,received_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, tuple(lead.values()))

        imported += 1
        print(f"  ✅ {company_name:<30} | {company_size:<12} | {industry:<12} | {region}")

    conn.commit()
    conn.close()

    print(f"\n{'='*60}")
    print(f"✅ Imported: {imported} contacts")
    print(f"⏭️  Skipped:  {skipped} (already in DB)")
    print(f"{'='*60}")
    print(f"\nNow run GET /analyze to see the analysis!")

if __name__ == "__main__":
    run()
