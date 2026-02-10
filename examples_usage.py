"""
Contoh penggunaan Spotify Client dengan semua fitur lengkap
"""
import os
from dotenv import load_dotenv
from utils.spotify_client import SpotifyClient
import json

# Load environment variables
load_dotenv()

# Initialize client
client = SpotifyClient(
    client_id=os.getenv('SPOTIFY_CLIENT_ID'),
    client_secret=os.getenv('SPOTIFY_CLIENT_SECRET'),
    redirect_uri=os.getenv('SPOTIFY_REDIRECT_URI')
)

print("🎵 Spotify Data Extraction Examples\n")

# ============================================================================
# Example 1: Recently Played dengan Audio Features
# ============================================================================
print("=" * 70)
print("1. RECENTLY PLAYED TRACKS (dengan Audio Features)")
print("=" * 70)

recently_played = client.get_recently_played(limit=5, include_audio_features=True)

for i, track in enumerate(recently_played, 1):
    print(f"\n{i}. {track['track_name']} - {track['artist_name']}")
    print(f"   Album: {track['album_name']} ({track['album_release_date']})")
    print(f"   Played at: {track['played_at']}")
    print(f"   Duration: {track['duration_ms'] / 1000:.0f}s | Popularity: {track['popularity']}")
    
    # Audio features
    if 'audio_features' in track:
        af = track['audio_features']
        print(f"   🎼 Audio Features:")
        print(f"      Danceability: {af['danceability']:.2f} | Energy: {af['energy']:.2f}")
        print(f"      Valence: {af['valence']:.2f} | Tempo: {af['tempo']:.0f} BPM")
    
    # Multiple artists
    if len(track['artists']) > 1:
        print(f"   👥 Featuring: {', '.join([a['name'] for a in track['artists'][1:]])}")

# ============================================================================
# Example 2: Current Playback
# ============================================================================
print("\n" + "=" * 70)
print("2. CURRENT PLAYBACK")
print("=" * 70)

current = client.get_current_playback()
if current:
    print(f"\n🎧 Currently {'Playing' if current['is_playing'] else 'Paused'}:")
    print(f"   Track: {current['track_name']} - {current['artist_name']}")
    print(f"   Album: {current['album_name']}")
    print(f"   Device: {current['device_name']} ({current['device_type']})")
    print(f"   Progress: {current['progress_ms'] / 1000:.0f}s")
    print(f"   Shuffle: {current['shuffle_state']} | Repeat: {current['repeat_state']}")
    
    if current['context_type']:
        print(f"   Context: Playing from {current['context_type']}")
else:
    print("\n❌ No active playback")

# ============================================================================
# Example 3: Top Tracks
# ============================================================================
print("\n" + "=" * 70)
print("3. TOP TRACKS (Last 4 Weeks)")
print("=" * 70)

top_tracks = client.get_top_tracks(time_range="short_term", limit=5)

for i, track in enumerate(top_tracks, 1):
    print(f"\n{i}. {track['track_name']} - {track['artist_name']}")
    print(f"   Album: {track['album_name']}")
    print(f"   Popularity: {track['popularity']} | Duration: {track['duration_ms'] / 1000:.0f}s")

# ============================================================================
# Example 4: Top Artists
# ============================================================================
print("\n" + "=" * 70)
print("4. TOP ARTISTS (Last 6 Months)")
print("=" * 70)

top_artists = client.get_top_artists(time_range="medium_term", limit=5)

for i, artist in enumerate(top_artists, 1):
    print(f"\n{i}. {artist['artist_name']}")
    print(f"   Genres: {', '.join(artist['genres'][:3]) if artist['genres'] else 'N/A'}")
    print(f"   Popularity: {artist['popularity']} | Followers: {artist['followers']:,}")

# ============================================================================
# Example 5: User Playlists
# ============================================================================
print("\n" + "=" * 70)
print("5. USER PLAYLISTS")
print("=" * 70)

playlists = client.get_user_playlists(limit=5)

for i, playlist in enumerate(playlists, 1):
    print(f"\n{i}. {playlist['playlist_name']}")
    print(f"   Owner: {playlist['owner_name']}")
    print(f"   Tracks: {playlist['total_tracks']} | Public: {playlist['public']}")
    if playlist['description']:
        print(f"   Description: {playlist['description'][:60]}...")

# ============================================================================
# Example 6: Saved Tracks
# ============================================================================
print("\n" + "=" * 70)
print("6. SAVED/LIKED TRACKS (Sample)")
print("=" * 70)

saved_tracks = client.get_saved_tracks(limit=5)

for i, track in enumerate(saved_tracks, 1):
    print(f"\n{i}. {track['track_name']} - {track['artist_name']}")
    print(f"   Added at: {track['added_at']}")
    print(f"   Popularity: {track['popularity']}")

# ============================================================================
# Example 7: Complete Listening Snapshot
# ============================================================================
print("\n" + "=" * 70)
print("7. COMPLETE LISTENING SNAPSHOT")
print("=" * 70)

print("\n⏳ Fetching complete snapshot (this may take a moment)...\n")

snapshot = client.get_complete_listening_snapshot(recently_played_limit=10)

print("✅ Snapshot Summary:")
print(f"   Timestamp: {snapshot['snapshot_timestamp']}")
print(f"   Recently Played: {len(snapshot['recently_played'])} tracks")
print(f"   Top Tracks (Short): {len(snapshot['top_tracks_short'])} tracks")
print(f"   Top Tracks (Medium): {len(snapshot['top_tracks_medium'])} tracks")
print(f"   Top Artists (Short): {len(snapshot['top_artists_short'])} artists")
print(f"   Top Artists (Medium): {len(snapshot['top_artists_medium'])} artists")
print(f"   Saved Tracks Sample: {len(snapshot['saved_tracks_sample'])} tracks")
print(f"   Playlists: {len(snapshot['playlists'])} playlists")

if snapshot['current_playback']:
    print(f"   Current Playback: {snapshot['current_playback']['track_name']}")
else:
    print(f"   Current Playback: None")

# ============================================================================
# Example 8: Artist & Album Details
# ============================================================================
print("\n" + "=" * 70)
print("8. DETAILED ARTIST & ALBUM INFO")
print("=" * 70)

# Get artist IDs from recently played
artist_ids = list(set([track['artist_id'] for track in recently_played[:3]]))
artist_details = client.get_artist_details(artist_ids)

print("\n🎤 Artist Details:")
for artist in artist_details:
    print(f"\n   {artist['artist_name']}")
    print(f"   Genres: {', '.join(artist['genres']) if artist['genres'] else 'N/A'}")
    print(f"   Followers: {artist['followers']:,}")
    print(f"   Popularity: {artist['popularity']}")

# Get album IDs from recently played
album_ids = list(set([track['album_id'] for track in recently_played[:3]]))
album_details = client.get_album_details(album_ids)

print("\n💿 Album Details:")
for album in album_details:
    print(f"\n   {album['album_name']}")
    print(f"   Type: {album['album_type']} | Label: {album['label']}")
    print(f"   Release: {album['release_date']} | Tracks: {album['total_tracks']}")
    print(f"   Popularity: {album['popularity']}")

# ============================================================================
# Save snapshot to JSON (optional)
# ============================================================================
print("\n" + "=" * 70)
print("9. SAVE TO JSON")
print("=" * 70)

save_to_file = input("\nSave complete snapshot to JSON file? (y/n): ").lower()

if save_to_file == 'y':
    filename = f"spotify_snapshot_{snapshot['snapshot_timestamp'].replace(':', '-')}.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(snapshot, f, indent=2, ensure_ascii=False)
    print(f"✅ Saved to {filename}")
else:
    print("⏭️  Skipped")

print("\n" + "=" * 70)
print("✨ All examples completed!")
print("=" * 70)
