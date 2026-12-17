# 0002. DuckDB dan GitHub Actions menggantikan BigQuery dan Prefect

- Status: Diterima
- Tanggal: 2026-12-17

## Konteks

Datanya kecil: paling banyak 50 lagu per jam, kira-kira beberapa ribu baris per tahun. Stack lama ([0001](0001-stack-awal-prefect-gcs-bigquery.md)) membutuhkan proyek GCP, service account key, bucket, tiga dataset, dan worker Prefect yang harus menyala terus. Biaya perawatannya jauh di atas ukuran data, dan pipeline-nya mati diam-diam setelah Februari 2026.

Repo ini juga dipakai sebagai portfolio: orang lain harus bisa meng-clone dan menjalankannya tanpa akun cloud.

## Keputusan

- **Gudang data:** DuckDB, satu file lokal (`spotify.duckdb`, tidak di-commit), dibangun ulang dari data mentah.
- **Transformasi:** tetap dbt, dengan adapter `dbt-duckdb`. Model lama dipindahkan dengan penyesuaian dialek SQL.
- **Jadwal:** GitHub Actions cron tiap jam. Tidak ada orkestrator terpisah: dua langkah (extract lalu `dbt build`) tidak butuh DAG.
- **Secret:** hanya `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REFRESH_TOKEN` di GitHub Secrets.

## Pilihan lain yang ditimbang

- **Memperbaiki stack lama** — tetap butuh worker yang selalu menyala dan key GCP; masalah utamanya (biaya perawatan) tidak hilang.
- **BigQuery tanpa Prefect (load job dari GitHub Actions)** — menghapus worker, tapi masih butuh key GCP dan setup cloud untuk data sebesar satu file.
- **Airflow / Dagster** — orkestrator penuh untuk dua langkah; berlebihan.
- **SQLite** — bisa, tapi DuckDB membaca JSON langsung, kuat untuk analitik, dan punya adapter dbt yang matang.

## Akibat

- Tanpa biaya dan tanpa server; siapa pun bisa menjalankan `dbt build` di laptop.
- CI bisa menjalankan seluruh transformasi dan test, bukan hanya unit test Python.
- Repo ini tidak lagi menunjukkan GCP/BigQuery. Keahlian itu perlu ditunjukkan di proyek lain.
- Jadwal GitHub Actions bisa terlambat beberapa menit; tidak masalah karena Spotify menyimpan 50 lagu terakhir (sekitar 3 jam musik).
- Di repo privat, menit Actions terpakai (sekitar 1–2 menit per jalan, ±1.000–1.500 menit per bulan, di bawah kuota gratis 2.000). Di repo publik gratis.
- Di repo publik, GitHub menonaktifkan workflow terjadwal setelah 60 hari tanpa aktivitas; commit data dari workflow ini menjaga repo tetap aktif selama masih ada lagu yang didengar.
