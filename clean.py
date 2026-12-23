"""Step 1: clean raw data, answer the 12 questions, save small files for analysis and dashboard."""
import os, re, duckdb

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sql = open("queries.sql", encoding="utf-8").read()
os.makedirs("outputs", exist_ok=True)
os.chdir("data")
con = duckdb.connect()

# build tables (everything before Q1)
con.execute(sql.split("-- Q1\n")[0])

# answer table
report = "# Zippto Night Owl: answer table\n"
for block in re.split(r"\n(?=-- Q\d)", sql.split("-- CHECKS")[0])[1:]:
    title, query = block.split("\n", 1)
    report += f"\n## {title[3:]}\n```sql\n{query.strip()}\n```\n{con.execute(query).df().to_markdown(index=False, floatfmt='.2f')}\n"
open("../outputs/answers.md", "w", encoding="utf-8").write(report)

# one row per delivered order, with its own margin
con.execute("""
COPY (
  WITH s AS (SELECT *, count(*) OVER (PARTITION BY store_id, ts::DATE, is_night) AS n FROM o)
  SELECT s.order_id, s.customer_id, s.store_id, s.city, s.ts, s.is_night, s.since_launch,
    date_trunc('week', s.ts)::DATE AS week,
    CASE WHEN hour(ts)<4 THEN '00-04 night' WHEN hour(ts)<10 THEN '04-10'
         WHEN hour(ts)<16 THEN '10-16' WHEN hour(ts)<22 THEN '16-22' ELSE '22-24' END AS hour_band,
    coalesce(e.experiment_group,'unassigned') AS grp,
    gmv, discount, delivery_fee, refund, net_rev::DOUBLE AS net_rev, rider::DOUBLE AS rider, 7::DOUBLE AS packaging,
    CASE WHEN is_night AND since_launch THEN 2300.0/n ELSE 0 END::DOUBLE AS store_cost,
    (net_rev - rider - 7 - CASE WHEN is_night AND since_launch THEN 2300.0/n ELSE 0 END)::DOUBLE AS margin,
    (delivered_minutes<=promised_minutes)::INT AS on_time
  FROM s LEFT JOIN read_csv('experiment_assignment.csv') e USING (customer_id)
) TO '../outputs/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)""")

empty = con.execute("""SELECT (SELECT stores*nights FROM nightcost) -
  count(DISTINCT (store_id, ts::DATE)) FROM o WHERE is_night AND since_launch""").fetchone()[0]
print("Store-nights with no orders:", empty)
print("Done. See outputs/answers.md")
