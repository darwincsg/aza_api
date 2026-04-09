#!/usr/bin/env bash
echo "Iniciando API en http://0.0.0.0:8000"
exec uvicorn app.main:app --reload --host 0.0.0.0 --port 8998
