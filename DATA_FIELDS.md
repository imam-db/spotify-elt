# Spotify Data Fields Documentation

Dokumentasi lengkap semua field data yang ditarik dari Spotify API.

## 📊 Data yang Tersedia

### 1. Recently Played Tracks (Lengkap)

**Endpoint:** `GET /v1/me/player/recently-played`

#### Playback Information
- `played_at` - Timestamp kapan track diputar (ISO 8601)
- `context_type` - Tipe context (playlist, album, artist, dll)
- `context_uri` - URI dari context (playlist/album yang sedang diputar)

#### Track Information
- `track_id` - Spotify ID untuk track
- `track_name` - Nama track
- `track_uri` - Spotify URI untuk track
- `track_number` - Nomor track di album
- `disc_number` - Nomor disc (untuk multi-disc albums)
- `duration_ms` - Durasi track dalam milliseconds
- `popularity` - Popularity score (0-100)
- `explicit` - Boolean, apakah track explicit
- `is_local` - Boolean, apakah track adalah file lokal
- `preview_url` - URL untuk 30 detik preview
- `isrc` - International Standard Recording Code

#### Artists Information (Multiple Artists)
- `artists` - Array of all artists dengan:
  - `id` - Artist ID
  - `name` - Artist name
  - `uri` - Artist URI
- `artist_id` - Primary artist ID (backward compatibility)
- `artist_name` - Primary artist name

#### Album Information
- `album_id` - Album ID
- `album_name` - Album name
- `album_uri` - Album URI
- `album_type` - Type: album, single, compilation
- `album_release_date` - Release date (YYYY-MM-DD atau YYYY)
- `album_release_date_precision` - Precision: year, month, day
- `album_total_tracks` - Total tracks di album
- `album_images` - Array of image objects (berbagai ukuran)

#### Availability
- `available_markets` - Array of country codes dimana track tersedia

#### Audio Features (Optional)
Jika `include_audio_features=True`:
- `danceability` - 0.0 to 1.0 (seberapa cocok untuk dancing)
- `energy` - 0.0 to 1.0 (intensitas dan aktivitas)
- `key` - 0 to 11 (pitch class notation)
- `loudness` - -60 to 0 dB (overall loudness)
- `mode` - 0 (minor) atau 1 (major)
- `speechiness` - 0.0 to 1.0 (presence of spoken words)
- `acousticness` - 0.0 to 1.0 (confidence measure)
- `instrumentalness` - 0.0 to 1.0 (predicts no vocals)
- `liveness` - 0.0 to 1.0 (presence of audience)
- `valence` - 0.0 to 1.0 (musical positiveness)
- `tempo` - BPM (beats per minute)
- `time_signature` - 3 to 7 (estimated time signature)

---

### 2. Current Playback

**Endpoint:** `GET /v1/me/player`

#### Playback State
- `timestamp` - Unix timestamp dari server
- `progress_ms` - Progress dalam milliseconds
- `is_playing` - Boolean, sedang playing atau paused
- `currently_playing_type` - track, episode, ad, unknown

#### Device Information
- `device_id` - ID dari device
- `device_name` - Nama device (e.g., "iPhone", "Web Player")
- `device_type` - computer, smartphone, speaker, dll
- `device_volume` - Volume percentage (0-100)

#### Playback Settings
- `shuffle_state` - Boolean, shuffle on/off
- `repeat_state` - off, track, context

#### Context
- `context_type` - playlist, album, artist, show
- `context_uri` - URI dari context

#### Track Info (Basic)
- `track_id`, `track_name`, `artist_name`, `album_name`

---

### 3. Top Tracks

**Endpoint:** `GET /v1/me/top/tracks`

Semua field sama seperti Recently Played, plus:
- `time_range` - short_term (4 weeks), medium_term (6 months), long_term (years)

---

### 4. Top Artists

**Endpoint:** `GET /v1/me/top/artists`

#### Artist Information
- `artist_id` - Spotify ID
- `artist_name` - Nama artist
- `artist_uri` - Spotify URI
- `genres` - Array of genre strings
- `popularity` - Popularity score (0-100)
- `followers` - Total follower count
- `images` - Array of image objects
- `time_range` - short_term, medium_term, long_term

---

### 5. Saved/Liked Tracks

**Endpoint:** `GET /v1/me/tracks`

Semua field sama seperti Recently Played, plus:
- `added_at` - Timestamp kapan track di-save (ISO 8601)

---

### 6. Artist Details (Extended)

**Endpoint:** `GET /v1/artists`

- `artist_id` - Spotify ID
- `artist_name` - Nama artist
- `artist_uri` - Spotify URI
- `genres` - Array of genres
- `popularity` - Popularity score
- `followers` - Total followers
- `images` - Array of images (berbagai ukuran)

---

### 7. Album Details (Extended)

**Endpoint:** `GET /v1/albums`

- `album_id` - Spotify ID
- `album_name` - Nama album
- `album_uri` - Spotify URI
- `album_type` - album, single, compilation
- `release_date` - Release date
- `release_date_precision` - year, month, day
- `total_tracks` - Total tracks
- `label` - Record label
- `popularity` - Popularity score
- `genres` - Array of genres
- `artists` - Array of artists
- `images` - Array of images
- `copyrights` - Copyright information
- `available_markets` - Array of country codes

---

### 8. User Playlists

**Endpoint:** `GET /v1/me/playlists`

- `playlist_id` - Spotify ID
- `playlist_name` - Nama playlist
- `playlist_uri` - Spotify URI
- `description` - Deskripsi playlist
- `owner_id` - Owner's Spotify ID
- `owner_name` - Owner's display name
- `public` - Boolean, public atau private
- `collaborative` - Boolean, collaborative playlist
- `total_tracks` - Total tracks di playlist
- `snapshot_id` - Version identifier
- `images` - Array of images

---

## 🎯 Complete Listening Snapshot

Method `get_complete_listening_snapshot()` menggabungkan semua data di atas:

```python
{
    'snapshot_timestamp': '2024-01-01T00:00:00',
    'recently_played': [...],           # 50 tracks dengan audio features
    'current_playback': {...},          # Currently playing (jika ada)
    'top_tracks_short': [...],          # Top 20 tracks (4 weeks)
    'top_tracks_medium': [...],         # Top 20 tracks (6 months)
    'top_artists_short': [...],         # Top 20 artists (4 weeks)
    'top_artists_medium': [...],        # Top 20 artists (6 months)
    'saved_tracks_sample': [...],       # 20 saved tracks
    'playlists': [...]                  # All user playlists
}
```

---

## 🚀 Cara Menggunakan

### Mode 1: Recently Played Only (Default)
```bash
python flows/spotify_etl.py
# atau
python flows/spotify_etl.py recently_played 50
```

Mengambil:
- 50 recently played tracks
- Audio features untuk semua tracks
- Multiple artists per track
- Album details lengkap

### Mode 2: Complete Snapshot
```bash
python flows/spotify_etl.py complete_snapshot 50
```

Mengambil SEMUA data:
- Recently played (50 tracks)
- Current playback
- Top tracks (short & medium term)
- Top artists (short & medium term)
- Saved tracks sample
- User playlists

---

## 📈 Analisis yang Bisa Dilakukan

Dengan data lengkap ini, kamu bisa analisis:

1. **Listening Patterns**
   - Jam berapa paling sering dengar musik
   - Genre favorit per waktu
   - Mood progression (valence, energy)

2. **Music Characteristics**
   - Danceability vs energy correlation
   - Tempo preferences
   - Acoustic vs electronic preference

3. **Artist & Genre Analysis**
   - Genre diversity
   - Artist loyalty
   - Discovery rate (new artists)

4. **Temporal Analysis**
   - Seasonal preferences
   - Trend changes over time
   - Album release impact

5. **Context Analysis**
   - Playlist vs album listening
   - Skip behavior
   - Repeat patterns

6. **Social Insights**
   - Playlist creation patterns
   - Collaborative playlist activity
   - Popular vs niche preferences

---

## ⚠️ Limitations

- Recently played: Max 50 tracks (Spotify API limit)
- Top tracks/artists: Max 50 per time range
- Audio features: Batch max 100 tracks
- Artist details: Batch max 50 artists
- Album details: Batch max 20 albums
- Rate limits: Spotify API has rate limiting

---

## 🔐 Required Scopes

Pastikan scope OAuth sudah include:
- `user-read-recently-played` - Recently played tracks
- `user-top-read` - Top tracks & artists
- `user-library-read` - Saved tracks
- `user-read-playback-state` - Current playback
- `user-read-currently-playing` - Currently playing track
