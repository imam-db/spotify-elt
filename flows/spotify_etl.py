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
from utils.state_manager import StateManager
from flows.config import (
    SPOTIFY_CLIENT_ID,
    SPOTIFY_CLIENT_SECRET,
    SPOTIFY_REDIRECT_URI,
    GCS_BUCKET_NAME
)


@task(
    name="extract_spotify_data",
    description="Extract recently played tracks dari Spotify API (incremental)",
    retries=3,
    retry_delay_seconds=60
)
def extract_spotify_data(limit: int = 50, after_timestamp: str = None) -> list:
    """
    Extract data dari Spotify API dengan incremental loading
    
    Args:
        limit: Max jumlah tracks per call (max 50)
        after_timestamp: ISO timestamp untuk incremental load
        
    Returns:
        List of tracks (bisa kosong jika tidak ada data baru)
    """
    client = SpotifyClient(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI
    )
    
    tracks = client.get_recently_played(limit=limit, after=after_timestamp)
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
    Main ELT flow untuk Spotify data dengan incremental loading
    Extract dan Load ke GCS, transformasi dilakukan oleh dbt
    
    Args:
        limit: Max jumlah tracks per API call (max 50)
    """
    print(f"🎵 Starting Spotify ELT Pipeline (Incremental Mode)...")
    
    # Initialize state manager
    gcs_client = GCSClient(bucket_name=GCS_BUCKET_NAME)
    state_manager = StateManager(gcs_client=gcs_client)
    
    # Get last sync timestamp
    last_timestamp = state_manager.get_last_timestamp()
    if last_timestamp:
        print(f"📅 Last sync: {last_timestamp}")
        print(f"📥 Fetching tracks played after {last_timestamp}...")
    else:
        print(f"📥 No previous sync found, fetching last {limit} tracks...")
    
    # Extract
    tracks = extract_spotify_data(limit=limit, after_timestamp=last_timestamp)
    
    # Check if there's new data
    if not tracks or len(tracks) == 0:
        print("✅ No new tracks to process")
        print("💡 Pipeline completed (no data to upload)")
        return {
            "tracks_extracted": 0,
            "tracks_uploaded": 0,
            "status": "no_new_data"
        }
    
    print(f"✅ Extracted {len(tracks)} new tracks")
    
    # Load to GCS
    print("☁️  Uploading to Google Cloud Storage...")
    gcs_uri = load_to_gcs(tracks)
    print(f"✅ Uploaded to {gcs_uri}")
    
    # Update state with latest timestamp
    latest_timestamp = tracks[0]['played_at']  # Tracks are sorted newest first
    state_manager.save_timestamp(latest_timestamp)
    print(f"💾 Updated state: {latest_timestamp}")
    
    print("🎉 Pipeline completed successfully!")
    print("💡 Run 'dbt run' to transform data in BigQuery")
    
    return {
        "tracks_extracted": len(tracks),
        "tracks_uploaded": len(tracks),
        "gcs_uri": gcs_uri,
        "last_timestamp": latest_timestamp,
        "status": "success"
    }


if __name__ == "__main__":
    # Run flow locally
    result = spotify_elt_flow()
    print(f"\n📈 Pipeline Result: {result}")
