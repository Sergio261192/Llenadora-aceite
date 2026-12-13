@echo off
rem Doble clic: importa en el proyecto TIA todo lo de esta carpeta, compila y guarda si no hay errores (TIA debe estar cerrado)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Generar_Todo.ps1"
pause
