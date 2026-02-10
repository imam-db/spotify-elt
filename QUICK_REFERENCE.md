# Quick Reference - Spotify Data Pipeline

## 🚀 Quick Start

### Run Pipeline

**Windows:**
```bash
run_spotify_etl.bat
```

**Linux/Mac:**
```bash
chmod +x run_spotify_etl.sh
./run_spotify_etl.sh
```

**Manual:**
```bash
# Recently played only
python flows/spotify_etl.py

# Complete snapshot
python flows/spotify_etl.py complete_snapshot
```

---

## 📊 Data Modes

### Mode 1: Recently Played (Default)
**Apa yang ditarik:**
- 50 recently played tracks
- Audio features (danceability, energy, tempo, dll)
- Multiple artists per track
- Album details lengkap

**Kapan digunakan:**
- Daily/hourly tracking
- Real-time listening analysis
- Minimal API calls

**Command:**
```bash
python flows/spotify_etl.py recently_played 50
```

---

### Mode 2: Complete Snapshot
**Apa yang ditarik:**
- Recently played (50 tracks)
- Current playback
- Top tracks (short & medium term)
- Top artists (short & medium term)
- Saved tracks sample
- User playlists

**Kapan digunakan:**
- Weekly/monthly comprehensive analysis
- Full listening profile
- Trend analysis

**Command:**
```bash
python flows/spotify_etl.py complete_snapshot 50
```

---

## 🎯 Common Use Cases

### 1. Daily Listening Tracker
```bash
# Run setiap hari jam 2 pagi
python flows/spotify_etl.py recently_played 50
```

### 2. Weekly Deep Dive
```bash
# Run setiap Minggu
python flows/spotify_etl.py complete_snapshot 50
```

### 3. Real-time Monitoring
```bash
# Run setiap jam
python flows/spotify_etl.py recently_played 20
```

---

## 📈 Data Analysis Examples

### Audio Features Analysis
```python
from utils.spotify_client import SpotifyClient

client = SpotifyClient(client_id, client_secret, redirect_uri)
tracks = client.get_recently_played(limit=50, include_audio_features=True)

# Analyze mood (valence)
avg_valence = sum(t['audio_features']['valence'] for t in tracks) / len(tracks)
print(f"Average mood: {avg_valence:.2f}")

# Analyze energy
avg_energy = sum(t['audio_features']['energy'] for t in tracks) / len(tracks)
print(f"Average energy: {avg_energy:.2f}")
```

### Genre Analysis
```python
# Get top artists with genres
top_artists = client.get_top_artists(time_range="medium_term", limit=50)

# Count genres
from collections import Counter
all_genres = [genre for artist in top_artists for genre in artist['genres']]
genre_counts = Counter(all_genres)

print("Top 5 genres:")
for genre, count in genre_counts.most_common(5):
    print(f"  {genre}: {count}")
```

### Listening Patterns
```python
from datetime import datetime

tracks = client.get_recently_played(limit=50)

# Group by hour
hours = [datetime.fromisoformat(t['played_at'].replace('Z', '+00:00')).hour 
         for t in tracks]

from collections import Counter
hour_counts = Counter(hours)

print("Most active hours:")
for hour, count in sorted(hour_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
    print(f"  {hour:02d}:00 - {count} tracks")
```

---

## 🔧 Troubleshooting

### Token Expired
```bash
# Delete cache dan re-authenticate
rm .spotify_cache
python test_spotify_auth.py
```

### GCS Upload Failed
```bash
# Test connection
python test_gcs_connection.py
```

### Missing Audio Features
```python
# Pastikan include_audio_features=True
tracks = client.get_recently_played(limit=50, include_audio_features=True)
```

---

## 📝 Environment Variables

```bash
# Required
SPOTIFY_CLIENT_ID=your_client_id
SPOTIFY_CLIENT_SECRET=your_client_secret
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback

# GCS
GOOGLE_APPLICATION_CREDENTIALS=./spotify-sa-key.json
GCS_BUCKET_NAME=your-bucket-name
```

---

## 🎨 Example Scripts

### Run Examples
```bash
# See all features in action
python examples_usage.py
```

### Test Authentication
```bash
python test_spotify_auth.py
```

### Test GCS Connection
```bash
python test_gcs_connection.py
```

---

## 📚 Documentation

- [DATA_FIELDS.md](DATA_FIELDS.md) - Semua field yang tersedia
- [ARCHITECTURE.md](ARCHITECTURE.md) - Arsitektur sistem
- [COST_OPTIMIZATION.md](COST_OPTIMIZATION.md) - Optimasi biaya
- [README.md](README.md) - Setup lengkap

---

## 🔗 API Limits

| Endpoint | Max Limit | Rate Limit |
|----------|-----------|------------|
| Recently Played | 50 | Standard |
| Top Tracks | 50 | Standard |
| Top Artists | 50 | Standard |
| Audio Features | 100 per request | Standard |
| Artist Details | 50 per request | Standard |
| Album Details | 20 per request | Standard |

**Note:** Spotify API rate limit adalah ~180 requests per minute per user.

---

## 💡 Tips

1. **Untuk daily tracking**: Gunakan `recently_played` mode
2. **Untuk weekly analysis**: Gunakan `complete_snapshot` mode
3. **Audio features**: Sangat berguna untuk mood/energy analysis
4. **Multiple artists**: Jangan lupa handle kolaborasi
5. **Time ranges**: 
   - `short_term` = 4 weeks
   - `medium_term` = 6 months
   - `long_term` = several years

---

## 🎵 Happy Analyzing!
