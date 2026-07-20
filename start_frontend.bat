@echo off
REM ============================================================
REM  SmartSheets - Inicio del Frontend (Windows)
REM  Limpia el puerto 3000 y cache de Next.js
REM ============================================================

echo [SmartSheets] Limpiando puerto 3000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :3000 ^| findstr LISTENING') do (
    echo [SmartSheets] Cerrando proceso PID %%a
    taskkill /F /PID %%a 2>nul
)

echo [SmartSheets] Limpiando cache de Next.js...
if exist "apps\web\.next" rmdir /s /q "apps\web\.next"

echo [SmartSheets] Arrancando frontend en http://localhost:3000
echo.
cd apps\web
npm run dev