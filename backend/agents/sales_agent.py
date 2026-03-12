import pandas as pd
import numpy as np


class SalesAgent:
    def __init__(self, df: pd.DataFrame, icp: dict):
        self.df   = df[df["deal_status"] == "won"].copy() if "deal_status" in df.columns else df.copy()
        self.icp  = icp
        self.name = "Sales Agent"
    
    def _call_groq(self, prompt):
        try:
            response = self.client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {"role": "system", "content": "You are a SaaS strategy expert."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
            )
            return response.choices[0].message.content

        except Exception as e:
            print("GROQ ERROR:", str(e))
            return "AI explanation temporarily unavailable."

    def _match_rate(self, field):
        if field not in self.df.columns or field not in self.icp:
            return None
        return round((self.df[field] == self.icp[field]).mean() * 100, 1)

    def analyze(self) -> dict:

        if self.df.empty:
            return {
                "agent": self.name,
                "alignment_score": 0,
                "field_scores": {},
                "dominant_segment": None,
                "revenue_by_segment": {},
                "weekly_trend": [],
                "total_deals": 0
            }

        fields = ["company_size", "industry", "region", "budget_range"]

        scores = {}
        for f in fields:
            score = self._match_rate(f)
            if score is not None:
                scores[f] = score

        overall = round(np.mean(list(scores.values())), 1) if scores else 0

        # revenue analysis
        if "deal_value" in self.df.columns:
            revenue_by_segment = (
                self.df.groupby("company_size")["deal_value"]
                .sum()
                .sort_values(ascending=False)
            )
        else:
            revenue_by_segment = self.df["company_size"].value_counts()

        # ✅ FIXED WEEKLY TREND (NO FUTURE WARNING)
        weekly = (
            self.df.groupby("week")["company_size"]
            .apply(lambda x: round((x == self.icp["company_size"]).mean() * 100, 1))
            .reset_index(name="icp_match_pct")
        )

        return {
            "agent":              self.name,
            "alignment_score":    overall,
            "field_scores":       scores,
            "dominant_segment":   self.df["company_size"].value_counts().idxmax(),
            "revenue_by_segment": revenue_by_segment.to_dict(),
            "weekly_trend":       weekly.to_dict(orient="records"),
            "total_deals":        len(self.df),
        }