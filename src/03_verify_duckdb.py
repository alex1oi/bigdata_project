"""Independent verification of the gold layer: recompute everything with DuckDB straight from the
bronze CSV (no Spark, no Trino, no Iceberg), then compare with
  (1) src/elo_check.py (pandas reference) and (2) the gold tables built by Trino.
Usage: python src/03_verify_duckdb.py results.csv      (the file is bronze: aws s3 cp s3://<bucket>/project/bronze/results/results.csv .)"""
import os, subprocess, sys
import duckdb

csv = sys.argv[1] if len(sys.argv) > 1 else "results.csv"
con = duckdb.connect()
con.execute(f"""CREATE VIEW m AS
  SELECT *, row_number() OVER () AS rn FROM read_csv_auto('{csv}', header=true)""")
con.execute("""CREATE VIEW since AS
  SELECT * FROM m WHERE date >= DATE '2000-01-01' AND home_score IS NOT NULL AND away_score IS NOT NULL""")

# ---- 1. home advantage by decade (non-neutral matches since 2000)
ha = con.execute("""SELECT substr(cast(year(date) AS varchar), 1, 3) || '0s' AS decade, count(*) AS matches,
    round(avg(CASE WHEN home_score > away_score THEN 1.0 ELSE 0 END), 4) AS home_win_rate,
    round(avg(CASE WHEN home_score = away_score THEN 1.0 ELSE 0 END), 4) AS draw_rate,
    round(avg(CASE WHEN home_score < away_score THEN 1.0 ELSE 0 END), 4) AS away_win_rate
  FROM since WHERE NOT neutral GROUP BY 1 ORDER BY 1""").fetchall()
print("DuckDB home advantage by decade:"); [print("  ", r) for r in ha]

# ---- 2. Elo (same formula as src/elo_check.py), rows read in date order from DuckDB
K, elo = 30, {}
for h, a, hs, as_, neu in con.execute(
        "SELECT home_team, away_team, home_score, away_score, neutral FROM since ORDER BY date, rn").fetchall():
    rh, ra = elo.get(h, 1500.0), elo.get(a, 1500.0)
    e = 1 / (1 + 10 ** ((ra - rh - (0 if neu else 100)) / 400))
    s = 1 if hs > as_ else 0 if hs < as_ else 0.5
    elo[h], elo[a] = rh + K * (s - e), ra - K * (s - e)
top = sorted(elo.items(), key=lambda kv: -kv[1])[:10]
print("DuckDB Elo top 10:"); [print(f"   {t:<22}{v:8.1f}") for t, v in top]

ok = True
# ---- 3. compare with the pandas reference
ref = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "elo_check.py"), csv],
                     capture_output=True, text=True).stdout
print("elo_check.py output:\n" + ref)
for t, v in top:
    line = [l for l in ref.splitlines() if l.startswith(t)]
    if not line or abs(float(line[0].split()[-1]) - v) > 1.0:
        ok = False; print("MISMATCH vs elo_check.py:", t, v, line)

# ---- 4. compare with the Trino gold tables
import trino
cur = trino.dbapi.connect(host=os.environ.get("GOLD_TRINO_HOST", "trino"), port=int(os.environ.get("GOLD_TRINO_PORT", 8080)),
                          user="lauris", catalog="lakehouse", schema="gold").cursor()
cur.execute("SELECT decade, matches, home_win_rate, draw_rate, away_win_rate FROM home_advantage_by_decade ORDER BY 1")
tr = [tuple(r) for r in cur.fetchall()]
if [tuple(r) for r in ha] != tr:
    ok = False; print("MISMATCH home_advantage_by_decade\n  duckdb:", ha, "\n  trino: ", tr)
cur.execute("SELECT team, elo FROM elo_ranking ORDER BY rank LIMIT 10"); te = cur.fetchall()
for (t1, v1), (t2, v2) in zip(top, te):
    if t1 != t2 or abs(v1 - v2) > 1.0:
        ok = False; print("MISMATCH Elo top 10:", (t1, v1), (t2, v2))
print("VERIFICATION", "PASSED: DuckDB = elo_check.py = Trino gold" if ok else "FAILED")
sys.exit(0 if ok else 1)
