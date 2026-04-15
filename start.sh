#!/usr/bin/env sh
set -eu

# Start backend API for Streamlit to call.
uvicorn main:app --host 0.0.0.0 --port 8000 &

# Serve Streamlit on Cloud Run provided port.
streamlit run app.py --server.port "${PORT:-8080}" --server.address 0.0.0.0 --server.headless true
