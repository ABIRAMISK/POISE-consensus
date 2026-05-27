@echo off
cd /d "C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27"
"C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" quick_exp7.py
if %errorlevel% equ 0 (
    echo Exp7 completed successfully
) else (
    echo Exp7 failed with exit code %errorlevel%
)
