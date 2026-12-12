from pathlib import Path
import time
import duckdb
import pandas as pd

STUDENT_ID = 2026201232
ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "data" / "events_w1.csv"
PARQUET_PATH = ROOT / "data" / "events_w1.parquet"

t0 = time.perf_counter()
df_csv = pd.read_csv(CSV_PATH)
csv_valid = df_csv[df_csv["is_valid"]].groupby("category", as_index=False)["amount"].agg(
    count="count",
    total_amount="sum",
    avg_amount="mean",
)
t_pd_csv = (time.perf_counter() - t0) * 1000

t0 = time.perf_counter()
df_pq = pd.read_parquet(PARQUET_PATH)
pq_valid = df_pq[df_pq["is_valid"]].groupby("category", as_index=False)["amount"].agg(
    count="count",
    total_amount="sum",
    avg_amount="mean",
)
t_pd_pq = (time.perf_counter() - t0) * 1000

con = duckdb.connect()
t0 = time.perf_counter()
ddb_res = con.execute(f"""
    SELECT
        category,
        COUNT(*) AS count,
        ROUND(SUM(amount), 2) AS total_amount,
        ROUND(AVG(amount), 2) AS avg_amount
    FROM read_parquet('{PARQUET_PATH.as_posix()}')
    WHERE is_valid = TRUE
    GROUP BY category
    ORDER BY category
""").fetchdf()
t_ddb = (time.perf_counter() - t0) * 1000

print(f"Student ID: {STUDENT_ID}")
print(f"pandas CSV read + group : {t_pd_csv:.2f} ms")
print(f"pandas Parquet read+grp : {t_pd_pq:.2f} ms")
print(f"DuckDB Parquet query    : {t_ddb:.2f} ms")
print("\nDuckDB result (valid events by category):")
print(ddb_res.to_string(index=False))
