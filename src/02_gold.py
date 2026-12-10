"""Gold layer through Trino: SQL tables from 02_gold.sql + the Elo ranking.

The Elo rating is sequential (each match depends on the previous ratings), which a set-based
SQL engine does badly (a recursive CTE over 26k rows hits Trino's recursion limit). So the
matches are read from Trino in date order, the ratings are computed in Python with exactly the
formula of src/elo_check.py (start 1500, K=30, +100 for the home team when not neutral), and the
result is written back to Iceberg (lakehouse.gold.elo_ranking) through Trino."""
import os, pathlib
import trino

conn = trino.dbapi.connect(host=os.environ.get("GOLD_TRINO_HOST", "trino"), port=int(os.environ.get("GOLD_TRINO_PORT", 8080)),
                           user="lauris", catalog="lakehouse", schema="gold")
cur = conn.cursor()
run = lambda q: (cur.execute(q), cur.fetchall())[1]

sql = pathlib.Path(__file__).with_name("02_gold.sql").read_text()
for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
    run(stmt)
    print("OK:", stmt.splitlines()[0][:80] if not stmt.startswith("--") else stmt.splitlines()[1][:80])

K = 30
matches = run("SELECT home_team, away_team, home_score, away_score, neutral FROM lakehouse.silver.results "
              "ORDER BY match_date, home_team, away_team")
elo, played = {}, {}
for h, a, hs, as_, neutral in matches:
    rh, ra = elo.get(h, 1500.0), elo.get(a, 1500.0)
    adv = 0 if neutral else 100
    e = 1 / (1 + 10 ** ((ra - rh - adv) / 400))
    s = 1 if hs > as_ else 0 if hs < as_ else 0.5
    elo[h], elo[a] = rh + K * (s - e), ra - K * (s - e)
    played[h], played[a] = played.get(h, 0) + 1, played.get(a, 0) + 1

run("CREATE OR REPLACE TABLE lakehouse.gold.elo_ranking (rank integer, team varchar, elo double, matches integer)")
ranked = sorted(elo.items(), key=lambda kv: -kv[1])
for i in range(0, len(ranked), 100):
    vals = ",".join("({}, '{}', {}, {})".format(r + 1, t.replace("'", "''"), round(e, 2), played[t])
                    for r, (t, e) in enumerate(ranked[i:i + 100], start=i))
    run("INSERT INTO lakehouse.gold.elo_ranking VALUES " + vals)
print("OK: lakehouse.gold.elo_ranking,", len(ranked), "teams")

for t in ("home_advantage_by_decade", "shootout_winners", "elo_ranking"):
    print(t, "->", run(f"SELECT count(*) FROM lakehouse.gold.{t}")[0][0], "rows")
