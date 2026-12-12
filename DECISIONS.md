# Texniki Qərarlar (`DECISIONS.md`)

1. **Sətir-sətir axın üçün Python Generator (`csv.DictReader`):** `47.6 MB` və `1,156,208` sətirlik CSV-ni bütünlüklə RAM-a yığmamaq üçün generator seçildi; pik yaddaş `0.07–0.08 MB` səviyyəsində qaldı.
2. **Ondalıq vergüllərin normallaşdırılması:** `amount` sahəsindəki `","` simvolları emal zamanı `"."` ilə əvəz olundu (`3,490` sətir düzəldildi), beləliklə məlumat itkisiz `float` kimi toplandı.
3. **Analitik saxlama üçün Parquet (`zstd`):** Həm `5.64 MB` həcm, həm `740.54 ms` yazma, həm də `13.92 ms` sütunlu oxuma göstəricisinə görə `Parquet (zstd)` JSON Lines və `snappy`-dən üstün nəticə verdi.
4. **Aqreqasiya mühərriki:** Üç üsul eyni nəticəni (`0.000000` fərq) versə də, `DuckDB` SQL `18895.16 ms` ilə ən sürətli icranı təmin etdi.
