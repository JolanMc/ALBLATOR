@echo off
rem ==========================================================================
rem  ablator.bat -- lanceur Windows (equivalent de bin/ablator).
rem  Charge l'env HF (.env + miroir) puis lance le CLI/TUI ablator depuis la
rem  racine du repo. Utilise le venv core (.venv-core, avec windows-curses)
rem  s'il existe, sinon le Python systeme.
rem
rem  Utilisation :
rem      bin\ablator.bat ui         REM lance la TUI
rem      bin\ablator.bat --version
rem  (Ajoute le dossier bin\ au PATH pour taper simplement `ablator ui`.)
rem ==========================================================================
setlocal EnableExtensions

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
cd /d "%ROOT%"

if not defined ABLATOR_ENV_LOADED call "%ROOT%\scripts\env_setup.bat" >nul

if exist "%ROOT%\.venv-core\Scripts\python.exe" (
  "%ROOT%\.venv-core\Scripts\python.exe" -m ablator %*
) else (
  py -3.12 -m ablator %* 2>nul || python -m ablator %*
)
