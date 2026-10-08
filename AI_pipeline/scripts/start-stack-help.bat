@echo off
REM Start the full local stack (3 terminals recommended).
REM   1) MongoDB must already be running on localhost:27017
REM   2) This script prints commands; run each in its own terminal.

echo.
echo === The IQ Olympiad full stack ===
echo.
echo [1] Python AI engine (from repo root):
echo     cd /d D:\rag-model-exam-iq
echo     .venv\Scripts\activate
echo     uvicorn src.api.app:app --reload --host 0.0.0.0 --port 8000
echo.
echo [2] NestJS API:
echo     cd /d D:\rag-model-exam-iq\Frontend\The_IQ_Olympiad\apps\api
echo     pnpm install
echo     pnpm run seed:super-admin
echo     pnpm run seed:questions
echo     pnpm run start:dev
echo.
echo [3] Next.js web:
echo     cd /d D:\rag-model-exam-iq\Frontend\The_IQ_Olympiad\apps\web
echo     pnpm install
echo     pnpm run dev
echo.
echo URLs:
echo   Web:      http://localhost:3000
echo   Nest API: http://localhost:4000/api/health
echo   AI API:   http://localhost:8000/health
echo   AI wire:  http://localhost:4000/api/ai/health
echo.
echo SUPER_ADMIN default: admin@iqolympiad.local / Admin123!
echo Mongo product DB: the_iq_olympiad
echo Mongo AI DB:      The_IQ_Olympiad-RAG
echo.
pause
