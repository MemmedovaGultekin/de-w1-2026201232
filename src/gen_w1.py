from pathlib import Path
import numpy as np
import pandas as pd

STUDENT_ID = 2026201232
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(STUDENT_ID)
n_rows = 100_000

df = pd.DataFrame({
    "event_id": np.arange(1, n_rows + 1, dtype=np.int64),
    "student_id": STUDENT_ID,
    "category": rng.choice(["click", "view", "purchase", "signup"], size=n_rows),
    "amount": np.round(rng.exponential(scale=25.0, size=n_rows), 2),
    "is_valid": rng.choice([True, False], size=n_rows, p=[0.95, 0.05]),
})

csv_path = DATA_DIR / "events_w1.csv"
parquet_path = DATA_DIR / "events_w1.parquet"

df.to_csv(csv_path, index=False)
df.to_parquet(parquet_path, index=False)

print(f"Generated {len(df)} rows for ID {STUDENT_ID}")
print(f"CSV:     {csv_path} ({csv_path.stat().st_size / 1024:.1f} KB)")
print(f"Parquet: {parquet_path} ({parquet_path.stat().st_size / 1024:.1f} KB)")
