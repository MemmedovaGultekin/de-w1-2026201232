# Həftə 1 Hesabatı — Data Engineering (`2026201232`)

- **Tələbə ID:** `2026201232`
- **İstifadəçi / Tarix:** `gultekin\acer` | `Saturday, December 12, 2026 1:40:56 PM`
- **Dataset (`sales_2026201232.csv`):** `1,156,208` sətir, `47.6 MB` (`800_000 + (sid * 7919) % 400_000` düsturu ilə yaradılıb).

## 1. Məlumat keyfiyyəti və təmizləmə
- `store` sütununda tərkibində vergül olan dəyər (`"Bakı, Nərimanov"`) düzgün ayrılıb (`csv.writer` / `csv.DictReader`).
- `amount` sütununda vergüllü onluq ayrıcısı (`"12,34"` formatı) olan **`3,490`** sətir nöqtəyə (`"."`) çevrilərək `float` tipinə gətirilib; oxuna bilməyən sətrlərin sayı **`0`** olub.
- `6` kateqoriya və `4` mağaza üzrə cəmi **`24`** (`category × store`) qrup hesablanıb.

## 2. Fayl formatlarının müqayisəsi (3 ölçmənin ortası)

| Format | Fayl Ölçüsü (MB) | Yazma (ms) | Tam Oxunma (ms) | Yalnız `amount` Sütunu (ms) |
| :--- | :---: | :---: | :---: | :---: |
| JSON Lines (`.jsonl`) | `113.20` | `28767.31` | `48916.83` | `14393.49` |
| Parquet (`snappy`) | `9.06` | `1439.06` | `14496.83` | `77.79` |
| Parquet (`zstd`) | `5.64` | `740.54` | `383.28` | `13.92` |

## 3. Emal üsullarının müqayisəsi (`category × store` cəmi)

| Üsul | İcra Vaxtı (ms) | Pik Yaddaş (`tracemalloc`) | Maks. Fərq |
| :--- | :---: | :---: | :---: |
| Python Generator (`process_gen.py` / `formats_and_bench.py`) | `33321.75` | `0.07 MB` | `0.000000` |
| `pandas` (`chunksize=100_000`) | `24883.36` | `7.94 MB` | `0.000000` |
| `DuckDB` SQL | `18895.16` | `0.11 MB` | `0.000000` |
