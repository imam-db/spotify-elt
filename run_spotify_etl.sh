#!/bin/bash

echo "========================================"
echo "Spotify ETL Pipeline Runner"
echo "========================================"
echo ""
echo "Select mode:"
echo "1. Recently Played Only (default)"
echo "2. Complete Snapshot (all data)"
echo ""
read -p "Enter choice (1 or 2): " mode

if [ "$mode" = "2" ]; then
    echo ""
    echo "Running Complete Snapshot mode..."
    uv run python flows/spotify_etl.py complete_snapshot 50
else
    echo ""
    echo "Running Recently Played mode..."
    uv run python flows/spotify_etl.py recently_played 50
fi

echo ""
echo "========================================"
echo "Pipeline completed!"
echo "========================================"
