@echo off
cd /d "%~dp0"
echo %date% %time% >> run.log
py -3.11 agent.py >> run.log 2>&1
