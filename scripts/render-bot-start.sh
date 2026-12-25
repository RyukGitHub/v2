#!/usr/bin/env sh
# Free Render plans omit background workers. Run Telethon in the background and
# keep the web process alive on PORT for health checks.
set -e
python -m ubb &
exec python server.py