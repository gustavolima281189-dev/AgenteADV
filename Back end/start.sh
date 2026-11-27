#!/bin/sh
# 4 workers: OCR é CPU-bound e cada requisição roda em thread própria
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers "${WEB_CONCURRENCY:-4}" --timeout-keep-alive 75
