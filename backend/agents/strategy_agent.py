import numpy as np
from groq import Groq

GROQ_MODEL = "llama-3.1-8b-instant"

class StrategyAgent:
    def __init__(self, mkt_result, sales_result, prod_result, icp, api_key):
        self.mkt = mkt_result
        self.sales = sales_result
        self.prod = prod_result
        self.icp = icp
        self.client = Groq(api_key=api_key)

    def aggregate_alignment(self):
        scores = {
            "marketing": self.mkt["alignment_score"],
            "sales": self.sales["alignment_score"],
            "product": self.prod["alignment_score"],
        }

        overall = round(np.mean(list(scores.values())), 1)

        if overall >= 70:
            status = "ALIGNED"
        elif overall >= 50:
            status = "MILD DRIFT"
        else:
            status = "SEVERE DRIFT"

        return {
            "scores": scores,
            "overall": overall,
            "status": status,
        }

    def _call_groq(self, prompt):
        response = self.client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "You are a SaaS strategy expert."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
        )
        return response.choices[0].message.content

    def explain_root_cause(self, alignment):
        prompt = f"""
You are a strategic SaaS analyst. Analyze this ICP alignment data:

📊 CURRENT ALIGNMENT:
• Marketing: {alignment['scores']['marketing']}%
• Sales: {alignment['scores']['sales']}%
• Product: {alignment['scores']['product']}%
• Overall: {alignment['overall']}% - Status: {alignment['status']}

🎯 TASK:
Provide a structured root cause analysis in this EXACT format:

**ROOT CAUSE:**
[Identify the primary issue in 1-2 sentences]

**KEY INSIGHTS:**
• [Insight 1 about the weakest agent]
• [Insight 2 about alignment patterns]
• [Insight 3 about business impact]

**IMMEDIATE ACTION:**
[One specific, actionable recommendation]

Keep it concise, data-driven, and actionable. Max 150 words.
"""
        return self._call_groq(prompt)

    def run_full_analysis(self):
        alignment = self.aggregate_alignment()
        explanation = self.explain_root_cause(alignment)

        return {
            "alignment": alignment,
            "root_cause": explanation,
            "icp": self.icp,
            "agent_results": {
                "marketing": self.mkt,
                "sales": self.sales,
                "product": self.prod,
            },
        }
    def simulate_scenario(self, scenario, alignment):
        prompt = f"""
You are a strategic business analyst. Simulate this scenario's impact:

📋 SCENARIO:
{scenario}

📊 CURRENT STATE:
• Marketing Alignment: {alignment['scores']['marketing']}%
• Sales Alignment: {alignment['scores']['sales']}%
• Product Alignment: {alignment['scores']['product']}%
• Overall Status: {alignment['overall']}% ({alignment['status']})

🎯 PROVIDE STRUCTURED PREDICTION:

**📈 REVENUE IMPACT:**
• Short-term (0-3 months): [+/- X%]
• Long-term (6-12 months): [+/- X%]
• Reasoning: [1 sentence]

**⚠️ RISK ASSESSMENT:**
• Churn Risk: [Low/Medium/High - X%]
• ICP Alignment Change: [+/- X%]
• Support Load: [+/- X%]

**🎯 ALIGNMENT IMPACT:**
• Marketing: [Impact description]
• Sales: [Impact description]
• Product: [Impact description]

**💡 STRATEGIC RECOMMENDATION:**
[Clear GO/NO-GO decision with 2-3 bullet points]

**⏱️ TIMELINE:**
[When to implement and expected results timeframe]

Be specific with numbers and percentages. Max 250 words.
"""

        return self._call_groq(prompt)