@echo off
rem Doble clic: exporta el proyecto TIA completo para Claude (TIA debe estar cerrado)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Exportar.ps1"
pause
