@echo off
echo ========================================
echo Spotify ETL Pipeline Runner
echo ========================================
echo.
echo Select mode:
echo 1. Recently Played Only (default)
echo 2. Complete Snapshot (all data)
echo.
set /p mode="Enter choice (1 or 2): "

if "%mode%"=="2" (
    echo.
    echo Running Complete Snapshot mode...
    cd /d "%~dp0"
    uv run python flows/spotify_etl.py complete_snapshot 50
) else (
    echo.
    echo Running Recently Played mode...
    cd /d "%~dp0"
    uv run python flows/spotify_etl.py recently_played 50
)

echo.
echo ========================================
echo Pipeline completed!
echo ========================================
pause

