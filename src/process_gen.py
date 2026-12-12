import csv
from pathlib import Path
import tracemalloc

SID = 2026201232
CSV_PATH = Path(f"sales_{SID}.csv")

def read_sales_rows(path: Path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            yield row

def aggregate_with_generator(path: Path):
    tracemalloc.start()
    totals = {}
    comma_count = 0
    invalid_count = 0
    total_rows = 0

    for row in read_sales_rows(path):
        total_rows += 1
        raw_amt = str(row["amount"]).strip()
        try:
            val = float(raw_amt)
        except ValueError:
            fixed_amt = raw_amt.replace(",", ".")
            try:
                val = float(fixed_amt)
                comma_count += 1
            except ValueError:
                invalid_count += 1
                continue

        key = (row["category"], row["store"])
        totals[key] = totals.get(key, 0.0) + val

    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "rows": total_rows,
        "comma_fixed": comma_count,
        "invalid_skipped": invalid_count,
        "peak_mb": peak_bytes / (1024 * 1024),
        "totals": totals,
    }

if __name__ == "__main__":
    res = aggregate_with_generator(CSV_PATH)
    print(f"Total rows: {res['rows']}")
    print(f"Comma-decimal rows fixed: {res['comma_fixed']}")
    print(f"Unparseable skipped: {res['invalid_skipped']}")
    print(f"Peak memory (tracemalloc): {res['peak_mb']:.2f} MB")
    print(f"Groups count (category x store): {len(res['totals'])}")
    for (cat, st), s in sorted(res["totals"].items()):
        print(f"  {cat} | {st}: {s:.2f}")
