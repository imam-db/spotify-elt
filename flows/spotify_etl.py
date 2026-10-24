"""
Spotify ELT pipeline (Prefect flow, no server required)
Extract recently played tracks → load raw JSONL to GCS
Transformations are done by dbt
"""
from prefect import flow, task
import argparse
import json
import uuid
from datetime import datetime, timezone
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
    SPOTIFY_REFRESH_TOKEN,
    GCS_BUCKET_NAME
)


@task(
    name="extract_spotify_data",
    description="Extract recently played tracks from the Spotify API (incremental)",
    retries=3,
    retry_delay_seconds=60
)
def extract_spotify_data(limit: int = 50, after_timestamp: str = None) -> list:
    """
    Extract data from the Spotify API with incremental loading
    
    Args:
        limit: Max number of tracks per call (max 50)
        after_timestamp: ISO timestamp for incremental loads
        
    Returns:
        List of tracks (may be empty when there is no new data)
    """
    client = SpotifyClient(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        refresh_token=SPOTIFY_REFRESH_TOKEN
    )
    
    tracks = client.get_recently_played(limit=limit, after=after_timestamp)
    return tracks


@task(
    name="load_to_gcs",
    description="Upload JSON data to Google Cloud Storage",
    retries=2,
    retry_delay_seconds=30
)
def load_to_gcs(tracks: list) -> str:
    """Land the batch unchanged (plus metadata) in the immutable raw zone."""
    now = datetime.now(timezone.utc)
    batch_id = uuid.uuid4().hex
    records = add_raw_metadata(tracks, batch_id=batch_id, loaded_at=now)
    gcs_client = GCSClient(bucket_name=GCS_BUCKET_NAME)
    return gcs_client.upload_jsonl(records, raw_object_path(now, batch_id))


RAW_PREFIX = "raw/spotify/recently_played"


def raw_object_path(loaded_at: datetime, batch_id: str) -> str:
    """Hive-partitioned, write-once object path: raw/.../dt=YYYY-MM-DD/<ts>_<batch>.jsonl"""
    return (
        f"{RAW_PREFIX}/dt={loaded_at:%Y-%m-%d}/"
        f"{loaded_at:%Y%m%dT%H%M%SZ}_{batch_id}.jsonl"
    )


def add_raw_metadata(tracks: list, batch_id: str, loaded_at: datetime) -> list:
    """Copy records unchanged and append lineage metadata columns."""
    ts = loaded_at.isoformat()
    return [{**t, "_loaded_at": ts, "_batch_id": batch_id} for t in tracks]


def latest_played_at(tracks: list) -> str:
    """Return the newest played_at (ISO-8601 UTC strings sort chronologically)."""
    return max(t["played_at"] for t in tracks)


@flow(
    name="spotify-elt-pipeline",
    description="ELT pipeline for Spotify data: API → GCS (transformations in dbt)",
    log_prints=True
)
def spotify_elt_flow(limit: int = 50):
    """
    Main ELT flow for Spotify data with incremental loading
    Extracts and loads to GCS; transformations are done by dbt
    
    Args:
        limit: Max number of tracks per API call (max 50)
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
    latest_timestamp = latest_played_at(tracks)
    state_manager.save_timestamp(latest_timestamp)
    print(f"💾 Updated state: {latest_timestamp}")
    
    print("🎉 Pipeline completed successfully!")
    print("💡 Run 'dbt build' to transform data in BigQuery")
    
    return {
        "tracks_extracted": len(tracks),
        "tracks_uploaded": len(tracks),
        "gcs_uri": gcs_uri,
        "last_timestamp": latest_timestamp,
        "status": "success"
    }


def main(argv=None) -> int:
    """Single CLI entrypoint. Runs the flow in-process; no Prefect server or worker needed."""
    parser = argparse.ArgumentParser(description="Spotify recently-played -> GCS")
    parser.add_argument("--limit", type=int, default=50, help="Max tracks per API call (1-50)")
    args = parser.parse_args(argv)
    if not 1 <= args.limit <= 50:
        parser.error("--limit must be between 1 and 50")
    result = spotify_elt_flow(limit=args.limit)
    print(json.dumps(result, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
