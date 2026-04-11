#!/bin/sh
set -e

attempt=0
until python3 manage.py migrate; do
  attempt=$((attempt + 1))
  if [ "$attempt" -ge 20 ]; then
    echo "Database was not ready after ${attempt} attempts"
    exit 1
  fi
  echo "Database not ready yet, retrying in 3s..."
  sleep 3
done

# Run with daphne
daphne -b 0.0.0.0\
    -p 8000\
    backend.asgi:application
