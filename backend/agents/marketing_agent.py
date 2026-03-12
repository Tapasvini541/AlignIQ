import pandas as pd
import numpy as np


class MarketingAgent:
    def __init__(self, df: pd.DataFrame, icp: dict):
        self.df   = df.copy()
        self.icp  = icp
        self.name = "Marketing Agent"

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
                "weekly_trend": [],
                "total_leads": 0,
                "icp_match_count": 0,
            }

        fields = ["company_size", "industry", "region", "budget_range"]

        scores = {}
        for f in fields:
            score = self._match_rate(f)
            if score is not None:
                scores[f] = score

        overall = round(np.mean(list(scores.values())), 1) if scores else 0

        # ✅ FIXED WEEKLY TREND (NO FUTURE WARNING)
        weekly = (
            self.df.groupby("week")["company_size"]
            .apply(lambda x: round((x == self.icp["company_size"]).mean() * 100, 1))
            .reset_index(name="icp_match_pct")
        )

        return {
            "agent":             self.name,
            "alignment_score":   overall,
            "field_scores":      scores,
            "dominant_segment":  self.df["company_size"].value_counts().idxmax(),
            "weekly_trend":      weekly.to_dict(orient="records"),
            "total_leads":       len(self.df),
            "icp_match_count":   int((self.df["company_size"] == self.icp["company_size"]).sum()),
        }