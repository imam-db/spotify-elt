# 0001. Stack awal: Prefect, GCS, BigQuery, dbt, Looker Studio

- Status: Digantikan oleh 0002
- Tanggal: 2026-02-10 (dicatat ulang 2026-12-17 dari isi repo)

## Konteks

Proyek dimulai sebagai latihan stack data engineering di Google Cloud, mengikuti pola DE Zoomcamp: orkestrator, data lake, gudang data, transformasi, dashboard.

## Keputusan

Prefect menjadwalkan flow harian yang mengambil `recently-played` dari Spotify dan menyimpannya sebagai JSONL di GCS (state kursor juga di GCS). BigQuery menjadi gudang data, dbt membangun model staging, dimensi, fakta, dan mart, Looker Studio untuk dashboard.

## Pilihan lain yang ditimbang

Tidak tercatat.

## Akibat

- Butuh proyek GCP, service account key, bucket, dataset, dan worker Prefect yang terus menyala.
- Tahap GCS → BigQuery tidak pernah dijadikan kode, dan jadwal harian kehilangan lagu di atas 50 per hari.
- Pipeline berhenti setelah Februari 2026. Digantikan oleh [0002](0002-duckdb-dan-github-actions.md).
