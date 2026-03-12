from dotenv import load_dotenv
import os
import pandas as pd
load_dotenv()

from agents import MarketingAgent, SalesAgent, ProductAgent, StrategyAgent

ICP = {
    "company_size": "small",
    "industry":     "saas",
    "region":       "north_america",
    "budget_range": "low",
    "use_case":     "automation"
}

print("Loading CSVs...")
mkt_df = pd.read_csv("data/marketing_leads.csv")
sal_df = pd.read_csv("data/sales_deals.csv")
prd_df = pd.read_csv("data/product_usage.csv")
print("CSVs OK")

print("Running Marketing Agent...")
mkt_result = MarketingAgent(mkt_df, ICP).analyze()
print("Marketing OK:", mkt_result["alignment_score"])

print("Running Sales Agent...")
sal_result = SalesAgent(sal_df, ICP).analyze()
print("Sales OK:", sal_result["alignment_score"])

print("Running Product Agent...")
prd_result = ProductAgent(prd_df, ICP).analyze()
print("Product OK:", prd_result["alignment_score"])

print("Running Strategy Agent...")
strategy = StrategyAgent(mkt_result, sal_result, prd_result, ICP, os.getenv("ANTHROPIC_API_KEY"))
result   = strategy.run_full_analysis()
print("Strategy OK:", result["alignment"]["status"])
print("Root cause:", result["root_cause"][:100])
