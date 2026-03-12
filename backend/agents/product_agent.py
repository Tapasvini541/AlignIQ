import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import LabelEncoder, StandardScaler


class ProductAgent:
    def __init__(self, df: pd.DataFrame, icp: dict, n_clusters: int = 3):
        self.df         = df.copy()
        self.icp        = icp
        self.n_clusters = n_clusters
        self.name       = "Product Agent"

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
                "cluster_profiles": {},
                "weekly_trend": [],
                "total_users": 0,
                "churn_rate": None
            }

        df_ml = self.df.copy()

        df_ml["size_encoded"]     = LabelEncoder().fit_transform(df_ml["company_size"])
        df_ml["industry_encoded"] = LabelEncoder().fit_transform(df_ml["industry"])

        features = ["size_encoded", "industry_encoded"]

        if "sessions_per_week" in df_ml.columns:
            features.append("sessions_per_week")

        if "features_used" in df_ml.columns:
            features.append("features_used")

        X = StandardScaler().fit_transform(df_ml[features])

        kmeans = KMeans(n_clusters=self.n_clusters, random_state=42, n_init=10)

        df_ml["cluster"] = kmeans.fit_predict(X)

        cluster_profiles = (
            df_ml.groupby("cluster")["company_size"]
            .value_counts()
            .unstack(fill_value=0)
        )

        largest_cluster  = df_ml["cluster"].value_counts().idxmax()
        dominant_segment = cluster_profiles.loc[largest_cluster].idxmax()

        fields  = ["company_size", "industry", "region"]

        scores = {}
        for f in fields:
            score = self._match_rate(f)
            if score is not None:
                scores[f] = score

        overall = round(np.mean(list(scores.values())), 1) if scores else 0

        # ✅ FIXED WEEKLY TREND
        weekly = (
            self.df.groupby("week")["company_size"]
            .apply(lambda x: round((x == self.icp["company_size"]).mean() * 100, 1))
            .reset_index(name="icp_match_pct")
        )

        return {
            "agent":            self.name,
            "alignment_score":  overall,
            "field_scores":     scores,
            "dominant_segment": str(dominant_segment),
            "cluster_profiles": cluster_profiles.to_dict(),
            "weekly_trend":     weekly.to_dict(orient="records"),
            "total_users":      len(self.df),
            "churn_rate":       round(self.df["churned"].mean() * 100, 1) if "churned" in self.df.columns else None,
        }