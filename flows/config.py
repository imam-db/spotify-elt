"""Configuration untuk Spotify ELT Pipeline"""
import os
from dotenv import load_dotenv

load_dotenv()

# Spotify Config
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
SPOTIFY_REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")

# GCP Config
GCS_BUCKET_NAME = os.getenv("GCS_BUCKET_NAME")
