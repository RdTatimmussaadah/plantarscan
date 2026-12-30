#!/usr/bin/env bash
# Jalankan server lokal dari folder backend:  bash scripts/run_local.sh
set -e
[ -f .env ] && set -a && . ./.env && set +a
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
