# Changelog - Data Enhancement Update

> **Legacy / historical.** This document describes an older setup (Prefect server/worker, service-account key files, `YYYY/MM/DD` raw layout, or menu scripts) that the pipeline no longer uses. The current setup is in the [README](../../README.md): single CLI `python -m flows.spotify_etl`, Cloud Scheduler → Cloud Run Job, Application Default Credentials, Spotify refresh token from env, and `dt=` partitioned raw files read through a BigQuery external table.

## 🎉 What's New

The Spotify pipeline now pulls **much richer and more comprehensive data** from the Spotify API!

---

## ✨ New Features

### 1. Enhanced Recently Played Tracks
**Before:**
- Basic track info (name, artist, album)
- Single artist only
- No audio features

**Now:**
- ✅ **Audio Features**: danceability, energy, tempo, valence, acousticness, instrumentalness, liveness, speechiness, etc.
- ✅ **Multiple Artists**: All artists on a track (for collaborations)
- ✅ **Album Details**: Release date, type, label, total tracks
- ✅ **Playback Context**: The playlist/album being played
- ✅ **Track Metadata**: ISRC code, preview URL, available markets
- ✅ **Track Details**: Track number, disc number, explicit flag

### 2. Current Playback Information
**NEW!** Real-time playback status:
- Currently playing track
- Device information (name, type, volume)
- Playback state (playing/paused, shuffle, repeat)
- Progress within the track
- Context (playlist/album/artist)

### 3. Top Tracks & Artists
**NEW!** Historical listening data:
- Top tracks by time range (4 weeks, 6 months, years)
- Top artists with genres and follower count
- Popularity metrics

### 4. User Playlists
**NEW!** Playlist information:
- All user playlists (public & private)
- Playlist metadata (owner, track count, description)
- Collaborative playlist status

### 5. Saved/Liked Tracks
**NEW!** Library data:
- Saved tracks with timestamps
- Full track details

### 6. Artist & Album Details (Extended)
**NEW!** Deep metadata:
- Artist genres, popularity, followers
- Album label, copyrights, release info
- High-quality images

### 7. Complete Listening Snapshot
**NEW!** One-call comprehensive data:
- Combines all data sources above
- Perfect for weekly/monthly analysis
- Efficient API usage

---

## 🔧 Technical Changes

### Updated Files

#### `utils/spotify_client.py`
- ✅ Enhanced `get_recently_played()` with audio features
- ✅ Added `get_current_playback()`
- ✅ Added `get_artist_details()`
- ✅ Added `get_album_details()`
- ✅ Added `get_user_playlists()`
- ✅ Added `get_top_artists()`
- ✅ Added `get_complete_listening_snapshot()`
- ✅ Updated OAuth scopes to include playback state

#### `flows/spotify_etl.py`
- ✅ Added mode parameter: `recently_played` vs `complete_snapshot`
- ✅ Enhanced extract task to handle multiple data types
- ✅ Updated load task for a flexible data structure
- ✅ Added command-line argument support

#### New Files
- ✅ `DATA_FIELDS.md` - Complete documentation of all fields
- ✅ `QUICK_REFERENCE.md` - Quick start guide
- ✅ `examples_usage.py` - Usage examples for all features
- ✅ `run_spotify_etl.sh` - Bash script for Linux/Mac
- ✅ `CHANGELOG_DATA_ENHANCEMENT.md` - This file

#### Updated Files
- ✅ `README.md` - Added mode documentation
- ✅ `.env.example` - Added scope documentation
- ✅ `run_spotify_etl.bat` - Added mode selection

---

## 📊 Data Comparison

### Before vs After

| Category | Before | After |
|----------|--------|-------|
| **Track Fields** | 11 | 25+ |
| **Audio Features** | ❌ | ✅ 13 features |
| **Artists per Track** | 1 | Multiple |
| **Album Details** | Basic | Extended |
| **Playback Context** | ❌ | ✅ |
| **Top Tracks** | ❌ | ✅ |
| **Top Artists** | ❌ | ✅ |
| **Playlists** | ❌ | ✅ |
| **Current Playback** | ❌ | ✅ |

---

## 🚀 How to Use

### Mode 1: Recently Played (Default)
```bash
python flows/spotify_etl.py
# or
python flows/spotify_etl.py recently_played 50
```

**Best for:**
- Daily/hourly tracking
- Real-time analysis
- Minimal API calls

### Mode 2: Complete Snapshot
```bash
python flows/spotify_etl.py complete_snapshot 50
```

**Best for:**
- Weekly/monthly comprehensive analysis
- Full listening profile
- Trend analysis over time

---

## 📈 New Analysis Possibilities

With this full data set, you can now analyze:

### 1. Music Characteristics
- Mood analysis (valence)
- Energy levels over time
- Danceability preferences
- Acoustic vs electronic preference
- Tempo patterns

### 2. Listening Behavior
- Peak listening hours
- Context analysis (playlist vs album)
- Skip patterns
- Repeat behavior
- Device preferences

### 3. Artist & Genre Insights
- Genre diversity
- Artist loyalty
- Discovery rate (new artists)
- Collaboration patterns
- Genre evolution over time

### 4. Temporal Patterns
- Seasonal preferences
- Weekday vs weekend
- Morning vs evening moods
- Trend changes

### 5. Social Insights
- Playlist creation patterns
- Collaborative playlist activity
- Popular vs niche preferences
- Follower growth tracking

---

## 🔐 OAuth Scopes

Updated scopes (automatically handled):
```
user-read-recently-played      # Recently played tracks
user-top-read                  # Top tracks & artists
user-library-read              # Saved tracks
user-read-playback-state       # Current playback info
user-read-currently-playing    # Currently playing track
```

**Note:** If you authenticated before, generate a new refresh token with `scripts/get_refresh_token.py` to get the new scopes.

---

## 🎯 Migration Guide

### Existing Users

1. **Update code:**
   ```bash
   git pull
   ```

2. **Re-authenticate (for the new scopes):**
   ```bash
   rm .spotify_cache
   python test_spotify_auth.py
   ```

3. **Test new features:**
   ```bash
   python examples_usage.py
   ```

4. **Run pipeline:**
   ```bash
   # Recently played (compatible with the existing setup)
   python flows/spotify_etl.py recently_played 50
   
   # Complete snapshot (new!)
   python flows/spotify_etl.py complete_snapshot 50
   ```

### Backward Compatibility

✅ **Fully backward compatible!**
- Default mode is still `recently_played`
- Existing scripts keep working
- Data structure extended, non-breaking

---

## 📚 Documentation

- **[DATA_FIELDS.md](DATA_FIELDS.md)** - All available fields
- **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)** - Quick start guide
- **[examples_usage.py](examples_usage.py)** - Code examples
- **[README.md](README.md)** - Full setup guide

---

## 🐛 Known Limitations

1. **API Limits:**
   - Recently played: Max 50 tracks
   - Top tracks/artists: Max 50 per time range
   - Audio features: Batch max 100 tracks

2. **Rate Limits:**
   - Spotify API: ~180 requests/minute per user
   - Complete snapshot uses ~6-8 API calls

3. **Data Freshness:**
   - Recently played: Updates in real-time
   - Top tracks/artists: Updates daily
   - Audio features: Static per track

---

## 🎵 What's Next?

Potential future enhancements:
- [ ] Playlist track details
- [ ] Audio analysis (detailed waveform data)
- [ ] Recommendations based on listening
- [ ] Social features (following, followers)
- [ ] Podcast listening data
- [ ] Queue information
- [ ] Lyrics integration

---

## 💬 Feedback

Have a suggestion or feature request? Feel free to open an issue!

---

**Version:** 2.0.0  
**Date:** 2024-01-01  
**Status:** ✅ Production Ready
