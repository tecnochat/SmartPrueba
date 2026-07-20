@echo off
REM ============================================================
REM  SmartSheets - Inicio del Backend (Windows)
REM  Limpia el puerto 8000 y arranca FastAPI con reload
REM ============================================================

echo [SmartSheets] Limpiando puerto 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    echo [SmartSheets] Cerrando proceso PID %%a
    taskkill /F /PID %%a 2>nul
)

echo [SmartSheets] Limpiando cache de Python...
if exist backend\__pycache__ rmdir /s /q backend\__pycache__

echo [SmartSheets] Arrancando backend en http://localhost:8000
echo [SmartSheets] Swagger disponible en http://localhost:8000/docs
echo.
cd backend
python -m uvicorn api.main:app --reload --port 8000