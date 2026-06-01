@echo off
title Dance Robot - Demo
cd /d "%~dp0"

if not exist "pose_env\Scripts\activate.bat" (
    echo Virtual environment not found: pose_env
    pause
    exit /b 1
)

call pose_env\Scripts\activate.bat
python -m webcam.main --demo

if errorlevel 1 (
    echo.
    echo App exited with an error.
    pause
)
