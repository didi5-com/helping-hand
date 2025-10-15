#!/bin/bash
# Install Python dependencies to .pythonlibs

PYTHON_PATH="/home/runner/workspace/.pythonlibs/lib/python3.11/site-packages"

mkdir -p "$PYTHON_PATH"

python3 -m pip install --quiet --target="$PYTHON_PATH" \
  Flask-Login \
  Flask-SQLAlchemy \
  Flask-Migrate \
  Flask-WTF \
  Flask-Mail \
  requests \
  python-dotenv \
  Pillow \
  email-validator \
  Werkzeug \
  psycopg2-binary

echo "Dependencies installed successfully!"
