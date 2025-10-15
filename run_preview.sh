#!/bin/bash
# Run Flask app with SQLite for preview
cd "$(dirname "$0")"

# Get absolute path
APP_DIR="$(pwd)"

# Override DATABASE_URL to use SQLite with absolute path
export DATABASE_URL="sqlite:///$APP_DIR/instance/helpinghands.db"

# Create instance directory if it doesn't exist
mkdir -p "$APP_DIR/instance"

# Run the Flask app
echo "Starting Flask server on port 5000..."
python3 main.py
