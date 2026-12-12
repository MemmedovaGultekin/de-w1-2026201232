import csv
import json
from pathlib import Path
import statistics
import time
import tracemalloc
import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

SID = 2026201232
CSV_PATH = Path(f"sales_{SID}.csv")
JSONL_PATH = Path(f"sales_{SID}.jsonl")
SNAPPY_PATH = Path(f"sales_{SID}_snappy.parquet")
ZSTD_PATH = Path(f"sales_{SID}_zstd.parquet")

def load_cleaned_df(path: Path) -> pd.DataFrame:
    df = pd.read_csv(
        path,
        dtype={
            "id": "int64",
            "category": "string",
            "store": "string",
            "amount": "string",
            "sold_at": "string",
        },
    )
    df["amount"] = pd.to_numeric(df["amount"].str.replace(",", ".", regex=False), errors="coerce")
    return df.dropna(subset=["amount"])

def avg_ms_of_3(fn):
    durations = []
    result = None
    for _ in range(3):
        t0 = time.perf_counter()
        result = fn()
        durations.append((time.perf_counter() - t0) * 1000.0)
    return statistics.mean(durations), result

def write_jsonl(df: pd.DataFrame, out_path: Path):
    records = df.to_dict(orient="records")
    with open(out_path, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def read_jsonl_full(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f]

def read_jsonl_amount_only(path: Path):
    vals = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            vals.append(json.loads(line)["amount"])
    return vals

df_clean = load_cleaned_df(CSV_PATH)
pa_table = pa.Table.from_pandas(df_clean, preserve_index=False)

w_jsonl_ms, _ = avg_ms_of_3(lambda: write_jsonl(df_clean, JSONL_PATH))
w_snappy_ms, _ = avg_ms_of_3(lambda: pq.write_table(pa_table, SNAPPY_PATH, compression="snappy"))
w_zstd_ms, _ = avg_ms_of_3(lambda: pq.write_table(pa_table, ZSTD_PATH, compression="zstd"))

r_jsonl_ms, _ = avg_ms_of_3(lambda: read_jsonl_full(JSONL_PATH))
r_snappy_ms, _ = avg_ms_of_3(lambda: pq.read_table(SNAPPY_PATH))
r_zstd_ms, _ = avg_ms_of_3(lambda: pq.read_table(ZSTD_PATH))

c_jsonl_ms, _ = avg_ms_of_3(lambda: read_jsonl_amount_only(JSONL_PATH))
c_snappy_ms, _ = avg_ms_of_3(lambda: pq.read_table(SNAPPY_PATH, columns=["amount"]))
c_zstd_ms, _ = avg_ms_of_3(lambda: pq.read_table(ZSTD_PATH, columns=["amount"]))

print("=== STEP 4: FORMAT BENCHMARKS (AVG OF 3 RUNS) ===")
for label, p, w_ms, r_ms, c_ms in [
    ("JSON Lines", JSONL_PATH, w_jsonl_ms, r_jsonl_ms, c_jsonl_ms),
    ("Parquet (snappy)", SNAPPY_PATH, w_snappy_ms, r_snappy_ms, c_snappy_ms),
    ("Parquet (zstd)", ZSTD_PATH, w_zstd_ms, r_zstd_ms, c_zstd_ms),
]:
    size_mb = p.stat().st_size / (1024 * 1024)
    print(
        f"{label:17s} | Size: {size_mb:6.2f} MB | "
        f"Write: {w_ms:8.2f} ms | Full Read: {r_ms:8.2f} ms | Amount Read: {c_ms:8.2f} ms"
    )

# Method 1: Generator
tracemalloc.start()
t0 = time.perf_counter()
gen_totals = {}
with open(CSV_PATH, "r", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        raw = str(row["amount"]).strip()
        try:
            val = float(raw)
        except ValueError:
            val = float(raw.replace(",", "."))
        key = (row["category"], row["store"])
        gen_totals[key] = gen_totals.get(key, 0.0) + val
gen_ms = (time.perf_counter() - t0) * 1000.0
_, gen_peak = tracemalloc.get_traced_memory()
tracemalloc.stop()

# Method 2: pandas chunksize
tracemalloc.start()
t0 = time.perf_counter()
parts = []
for chunk in pd.read_csv(CSV_PATH, chunksize=100_000, dtype={"amount": "string"}):
    chunk["amount"] = pd.to_numeric(chunk["amount"].str.replace(",", ".", regex=False), errors="coerce")
    parts.append(chunk.groupby(["category", "store"], as_index=False)["amount"].sum())
pd_res = pd.concat(parts, ignore_index=True).groupby(["category", "store"], as_index=False)["amount"].sum()
chunk_ms = (time.perf_counter() - t0) * 1000.0
_, chunk_peak = tracemalloc.get_traced_memory()
tracemalloc.stop()

# Method 3: DuckDB
tracemalloc.start()
t0 = time.perf_counter()
con = duckdb.connect()
ddb_res = con.execute(
    f"""
    SELECT
        category,
        store,
        SUM(CAST(REPLACE(amount, ',', '.') AS DOUBLE)) AS total_amount
    FROM read_csv_auto('{CSV_PATH.as_posix()}', all_varchar=TRUE)
    GROUP BY category, store
    ORDER BY category, store
    """
).fetchdf()
ddb_ms = (time.perf_counter() - t0) * 1000.0
_, ddb_peak = tracemalloc.get_traced_memory()
tracemalloc.stop()

print("\n=== STEP 5: THREE METHODS COMPARISON ===")
print(f"Generator        | Time: {gen_ms:8.2f} ms | Peak Mem: {gen_peak/(1024*1024):6.2f} MB")
print(f"pandas chunksize | Time: {chunk_ms:8.2f} ms | Peak Mem: {chunk_peak/(1024*1024):6.2f} MB")
print(f"DuckDB SQL       | Time: {ddb_ms:8.2f} ms | Peak Mem: {ddb_peak/(1024*1024):6.2f} MB")

ddb_map = {(r["category"], r["store"]): float(r["total_amount"]) for _, r in ddb_res.iterrows()}
pd_map = {(r["category"], r["store"]): float(r["amount"]) for _, r in pd_res.iterrows()}
max_diff_ddb = max(abs(gen_totals[k] - ddb_map[k]) for k in gen_totals)
max_diff_pd = max(abs(gen_totals[k] - pd_map[k]) for k in gen_totals)
print(f"Max diff (Generator vs DuckDB): {max_diff_ddb:.6f}")
print(f"Max diff (Generator vs pandas): {max_diff_pd:.6f}")
