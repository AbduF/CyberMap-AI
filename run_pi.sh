#!/usr/bin/env bash
# CyberMap AI - production mode (gunicorn 2 workers x 4 threads, ~55 MB RSS)
cd "$(dirname "$0")"
if [ -x ".venv/bin/gunicorn" ]; then
  exec .venv/bin/gunicorn -w 2 --threads 4 -k gthread -b 0.0.0.0:8000 app:app
else
  exec gunicorn -w 2 --threads 4 -k gthread -b 0.0.0.0:8000 app:app
fi
