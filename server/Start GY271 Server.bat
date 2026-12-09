@echo off
rem Starts the GY-271 home server in the background (no window). Settings: config.json.
start "" pythonw "%~dp0server.py"
