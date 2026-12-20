@echo off
REM ReadyChair: build the web app and start the server on http://127.0.0.1:8810
cd /d %~dp0
if not exist .venv (
  python -m venv .venv
  .venv\Scripts\pip install -r backend\requirements.txt
)
pushd frontend
if not exist node_modules call npm install
call npm run build
popd
cd backend
..\.venv\Scripts\python -m uvicorn app.main:app --port 8810
