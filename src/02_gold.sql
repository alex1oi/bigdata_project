-- Gold layer, run by src/02_gold.py through Trino (catalog "lakehouse" = Polaris REST).
-- Source: lakehouse.silver.* (copied from the Hadoop catalog by src/01b_silver_to_polaris.py).
CREATE SCHEMA IF NOT EXISTS lakehouse.gold;

CREATE OR REPLACE TABLE lakehouse.gold.home_advantage_by_decade AS
SELECT concat(substr(cast(year AS varchar), 1, 3), '0s') AS decade,
       count(*) AS matches,
       cast(round(avg(IF(result = 'home', 1e0, 0e0)), 4) AS double) AS home_win_rate,
       cast(round(avg(IF(result = 'draw', 1e0, 0e0)), 4) AS double) AS draw_rate,
       cast(round(avg(IF(result = 'away', 1e0, 0e0)), 4) AS double) AS away_win_rate
FROM lakehouse.silver.results
WHERE NOT neutral
GROUP BY 1;

CREATE OR REPLACE TABLE lakehouse.gold.shootout_winners AS
WITH p AS (
  SELECT home_team AS team, winner FROM lakehouse.silver.shootouts
  UNION ALL
  SELECT away_team AS team, winner FROM lakehouse.silver.shootouts)
SELECT team,
       count(*) AS shootouts,
       count_if(team = winner) AS wins,
       cast(round(cast(count_if(team = winner) AS double) / count(*), 4) AS double) AS win_rate
FROM p
GROUP BY team
HAVING count(*) >= 5;
