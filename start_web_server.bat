@echo off
echo ============================================
echo    FaceLock Web Application
echo ============================================
echo.
echo Starting web server...
echo.
echo Access URLs:
echo   Local:   http://localhost:5000
echo   Network: http://192.168.1.9:5000
echo.
echo Press Ctrl+C to stop the server
echo ============================================
echo.

cd /d "%~dp0"
py web_app.py

pause
