@echo off
cd /d "C:\Users\geral\Project_Herald"
.venv\Scripts\python.exe experiments\math1_gsm8k.py > full_run_out.txt 2>&1
echo EXIT=%ERRORLEVEL% >> full_run_out.txt
