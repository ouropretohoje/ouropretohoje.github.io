@echo off
rem Abre o site no seu computador para voce conferir antes de publicar
cd /d "%~dp0"
start "" http://localhost:8123
python -m http.server 8123 --bind 127.0.0.1 --directory public
pause
