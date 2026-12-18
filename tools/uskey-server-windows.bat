@echo off
setlocal
set "PLUGIN=%~dp0.."
set "SERVER=%PLUGIN%\tools\uskey-server.mjs"

if not exist "%SERVER%" (
  echo [X] uskey-server.mjs not found: %SERVER%
  pause
  exit /b 1
)

set "NODE="
for %%N in (node.exe) do if not defined NODE set "NODE=%%~$PATH:N"
if not defined NODE (
  for /f "delims=" %%B in ('dir /b /s "%USERPROFILE%\.config\magpie\runtimes\bun\*magpie-bun.exe" 2^>nul') do if not defined NODE set "NODE=%%B"
)
if not defined NODE (
  echo [X] node not found. install Node.js first: https://nodejs.org
  pause
  exit /b 1
)

echo using: %NODE%
echo plugin: %PLUGIN%
echo.
echo Starting Marvis uskey-server on 0.0.0.0:4617
echo Keep this window open. Press Ctrl+C to stop.
echo.

cd /d "%PLUGIN%"
"%NODE%" tools\uskey-server.mjs --host 0.0.0.0 --port 4617

pause
