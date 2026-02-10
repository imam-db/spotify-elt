"""
Spotify ELT Pipeline dengan Prefect
Extract recently played tracks → Load ke GCS
Transformasi dilakukan oleh dbt
"""
from prefect import flow, task
from prefect.tasks import task_input_hash
from datetime import timedelta
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.spotify_client import SpotifyClient
from utils.gcs_client import GCSClient
from flows.config import (
    SPOTIFY_CLIENT_ID,
    SPOTIFY_CLIENT_SECRET,
    SPOTIFY_REDIRECT_URI,
    GCS_BUCKET_NAME
)


@task(
    name="extract_spotify_data",
    description="Extract recently played tracks dari Spotify API",
    retries=3,
    retry_delay_seconds=60,
    cache_key_fn=task_input_hash,
    cache_expiration=timedelta(hours=1)
)
def extract_spotify_data(limit: int = 50) -> list:
    """Extract data dari Spotify API"""
    client = SpotifyClient(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI
    )
    
    tracks = client.get_recently_played(limit=limit)
    return tracks


@task(
    name="load_to_gcs",
    description="Upload JSON data ke Google Cloud Storage",
    retries=2,
    retry_delay_seconds=30
)
def load_to_gcs(tracks: list) -> str:
    """Load data ke GCS"""
    gcs_client = GCSClient(bucket_name=GCS_BUCKET_NAME)
    gcs_uri = gcs_client.upload_json(tracks, prefix="raw/spotify")
    return gcs_uri


@flow(
    name="spotify-elt-pipeline",
    description="ELT pipeline untuk Spotify data: API → GCS (transformasi oleh dbt)",
    log_prints=True
)
def spotify_elt_flow(limit: int = 50):
    """
    Main ELT flow untuk Spotify data
    Extract dan Load ke GCS, transformasi dilakukan oleh dbt
    
    Args:
        limit: Jumlah tracks yang akan di-fetch (max 50)
    """
    print(f"🎵 Starting Spotify ELT Pipeline...")
    
    # Extract
    print("📥 Extracting data from Spotify API...")
    tracks = extract_spotify_data(limit=limit)
    print(f"✅ Extracted {len(tracks)} tracks")
    
    # Load to GCS
    print("☁️  Uploading to Google Cloud Storage...")
    gcs_uri = load_to_gcs(tracks)
    print(f"✅ Uploaded to {gcs_uri}")
    
    print("🎉 Pipeline completed successfully!")
    print("💡 Run 'dbt run' to transform data in BigQuery")
    
    return {
        "tracks_extracted": len(tracks),
        "gcs_uri": gcs_uri
    }


if __name__ == "__main__":
    # Run flow locally
    result = spotify_elt_flow()
    print(f"\n📈 Pipeline Result: {result}")
