"""Independent check (pandas only, no Spark): home advantage by decade and Elo ranking since 2000."""
import sys
import pandas as pd

d = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "results.csv")
d = d[d.date >= "2000-01-01"].dropna(subset=["home_score", "away_score"]).copy()
d["home_score"] = d.home_score.astype(int)
d["away_score"] = d.away_score.astype(int)
nn = d[d.neutral == False].copy()
nn["decade"] = nn.date.str[:3] + "0s"
g = nn.groupby("decade").apply(lambda x: pd.Series({"matches": len(x), "home_win_rate": round((x.home_score > x.away_score).mean(), 4)}))
print(g)
K = 30
elo = {}
for r in d.sort_values("date").itertuples():
    h, a = elo.get(r.home_team, 1500.0), elo.get(r.away_team, 1500.0)
    adv = 0 if r.neutral else 100
    e = 1 / (1 + 10 ** ((a - h - adv) / 400))
    s = 1 if r.home_score > r.away_score else 0 if r.home_score < r.away_score else 0.5
    elo[r.home_team] = h + K * (s - e)
    elo[r.away_team] = a - K * (s - e)
print(pd.Series(elo).sort_values(ascending=False).head(10).round(0))
