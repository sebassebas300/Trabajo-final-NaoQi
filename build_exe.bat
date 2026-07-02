@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm NAO-Agent.spec
echo.
echo Build finalizado. Revisa dist\NAO-Agent\NAO-Agent.exe
pause
