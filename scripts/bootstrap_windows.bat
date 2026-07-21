@echo off
rem ==========================================================================
rem  bootstrap_windows.bat -- equivalent Windows de bootstrap_aws.sh.
rem  Installe TOUT sur un PC Windows (sans GPU, backends CPU, firewall interne) :
rem    - core ablator : venv .venv-core + windows-curses (TUI) + lanceur
rem    - erisforge    : pip fige (CPU)  -> .venv-erisforge
rem    - obliteratus  : pip fige (CPU)  -> .venv-obliteratus
rem    - heretic      : uv sync (CPU)   -> envs\heretic\.venv
rem  Idempotent : relancable. Installe, VERIFIE, imprime un recap.
rem
rem  Usage (depuis la racine du repo, dans un cmd) :
rem      scripts\bootstrap_windows.bat
rem      scripts\bootstrap_windows.bat --no-verify
rem
rem  NB structure : flux lineaire + sous-routines `call :xxx`. On evite les gros
rem  blocs `if(...)` avec parentheses litterales (piege du parseur batch).
rem ==========================================================================
setlocal EnableExtensions EnableDelayedExpansion

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
cd /d "%ROOT%"

set "VERIFY=1"
if /i "%~1"=="--no-verify" set "VERIFY=0"

rem Etat par etape pour le recap final.
set "PY=py -3.12"
set "S_ENV=?" & set "S_PY=?" & set "S_UV=?" & set "S_ABL=?"
set "S_ERIS_I=?" & set "S_OBL_I=?" & set "S_HER_I=?"
set "S_ERIS_V=-" & set "S_OBL_V=-" & set "S_HER_V=-"

call :step "0. Environnement HF -- .env + miroir PyPI interne"
call :setup_env

call :step "1. Prerequis -- Python 3.12, uv"
call :check_python
call :check_uv

call :step "1b. Core ablator -- venv .venv-core + windows-curses + lanceur"
call :install_core

call :step "2. erisforge + obliteratus -- pip fige, CPU, wheels locaux"
call :install_pip_backends

call :step "3. heretic -- uv, CPU"
call :install_heretic

if "%VERIFY%"=="0" goto :noverify
call :step "4. Verification -- imports / CLI, sans telecharger de modele"
call :verify_eris
call :verify_obl
call :verify_her
goto :recap
:noverify
call :step "4. Verification sautee -- --no-verify"

rem ==========================================================================
:recap
call :step "RECAP"
echo   backend        install    verify
echo   erisforge      !S_ERIS_I!         !S_ERIS_V!
echo   obliteratus    !S_OBL_I!         !S_OBL_V!
echo   heretic        !S_HER_I!         !S_HER_V!
echo.
echo   env HF: !S_ENV!   python: !S_PY!   uv: !S_UV!   core/ablator: !S_ABL!
echo.
echo   Lancer la TUI :   bin\alblator.bat ui
echo   Smoke CPU      :   .venv-obliteratus\Scripts\python.exe scripts\smoke_obliteratus_cpu.py
echo.
set "FINAL=0"
if "!S_ERIS_I!"=="FAIL" set "FINAL=1"
if "!S_OBL_I!"=="FAIL" set "FINAL=1"
if "!S_HER_I!"=="FAIL" set "FINAL=1"
if "%FINAL%"=="0" echo [OK] bootstrap termine.
if "%FINAL%"=="1" echo [X] bootstrap termine avec des echecs -- voir RECAP.
echo.
pause
exit /b %FINAL%

rem ==========================================================================
rem  Sous-routines (chacune pose sa variable S_*). Contexte top-level -> les
rem  parentheses litterales dans les echo/commandes sont sans danger ici.
rem ==========================================================================

:setup_env
if exist "%ROOT%\.env" goto :setup_env_have
echo [!] pas de .env -- copie du gabarit. REMPLIS HF_TOKEN / HF_ENDPOINT / UV_DEFAULT_INDEX.
copy /y "%ROOT%\.env.example" "%ROOT%\.env" >nul 2>&1
if not exist "%ROOT%\.env" copy /y "%ROOT%\env.example" "%ROOT%\.env" >nul 2>&1
echo     edite : notepad "%ROOT%\.env"
call "%ROOT%\scripts\env_setup.bat"
set "S_ENV=TODO"
exit /b 0
:setup_env_have
call "%ROOT%\scripts\env_setup.bat"
set "S_ENV=OK"
exit /b 0

:check_python
%PY% --version >nul 2>&1
if not errorlevel 1 goto :check_python_ok
set "PY=python"
%PY% --version >nul 2>&1
if not errorlevel 1 goto :check_python_ok
echo [X] Python 3.12 introuvable -- installe python.org 3.12 et coche "Add python.exe to PATH".
set "S_PY=FAIL"
exit /b 0
:check_python_ok
%PY% --version
set "S_PY=OK"
exit /b 0

:check_uv
where uv >nul 2>&1
if not errorlevel 1 goto :check_uv_ok
echo -^> uv absent, tentative d'install...
where winget >nul 2>&1 && winget install --id=astral-sh.uv -e --silent >nul 2>&1
where uv >nul 2>&1 || powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" >nul 2>&1
set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.cargo\bin;%PATH%"
where uv >nul 2>&1
if not errorlevel 1 goto :check_uv_ok
echo [X] uv indisponible (firewall ?) -- heretic sera saute. Installe uv via le canal interne.
set "S_UV=FAIL"
exit /b 0
:check_uv_ok
uv --version
set "S_UV=OK"
exit /b 0

:install_core
if not "%S_PY%"=="OK" goto :install_core_skip
if exist "%ROOT%\.venv-core" rmdir /s /q "%ROOT%\.venv-core"
%PY% -m venv "%ROOT%\.venv-core" >nul
"%ROOT%\.venv-core\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
"%ROOT%\.venv-core\Scripts\python.exe" -m pip install windows-curses >nul 2>&1
"%ROOT%\.venv-core\Scripts\python.exe" -m ablator --version >nul 2>&1
if errorlevel 1 goto :install_core_fail
echo [OK] core pret -- TUI : bin\alblator.bat ui
set "S_ABL=OK"
exit /b 0
:install_core_fail
echo [X] lanceur core KO (python -m ablator a echoue)
set "S_ABL=FAIL"
exit /b 0
:install_core_skip
echo [skip] saute (Python 3.12 manquant)
set "S_ABL=SKIP"
exit /b 0

:install_pip_backends
if not "%S_PY%"=="OK" goto :install_pip_skip
call "%ROOT%\scripts\reinstall_envs.bat" erisforge obliteratus
if exist "%ROOT%\.venv-erisforge\Scripts\python.exe" (set "S_ERIS_I=OK") else (set "S_ERIS_I=FAIL")
if exist "%ROOT%\.venv-obliteratus\Scripts\python.exe" (set "S_OBL_I=OK") else (set "S_OBL_I=FAIL")
exit /b 0
:install_pip_skip
echo [skip] saute (Python 3.12 manquant)
set "S_ERIS_I=SKIP" & set "S_OBL_I=SKIP"
exit /b 0

:install_heretic
if not "%S_UV%"=="OK" goto :install_heretic_skip
uv sync --project "%ROOT%\envs\heretic"
if exist "%ROOT%\envs\heretic\.venv\Scripts\python.exe" goto :install_heretic_ok
echo [X] uv sync heretic a echoue (voir envs\heretic\pyproject.toml).
set "S_HER_I=FAIL"
exit /b 0
:install_heretic_ok
echo [OK] heretic -- envs\heretic\.venv
set "S_HER_I=OK"
exit /b 0
:install_heretic_skip
echo [skip] saute (uv indisponible)
set "S_HER_I=SKIP"
exit /b 0

:verify_eris
if not exist "%ROOT%\.venv-erisforge\Scripts\python.exe" goto :verify_eris_skip
"%ROOT%\.venv-erisforge\Scripts\python.exe" -c "import erisforge, torch, transformers; print('erisforge OK | torch', torch.__version__)"
if errorlevel 1 (set "S_ERIS_V=FAIL") else (set "S_ERIS_V=OK")
exit /b 0
:verify_eris_skip
set "S_ERIS_V=SKIP"
exit /b 0

:verify_obl
if not exist "%ROOT%\.venv-obliteratus\Scripts\obliteratus.exe" goto :verify_obl_skip
"%ROOT%\.venv-obliteratus\Scripts\obliteratus.exe" --help >nul 2>&1
if errorlevel 1 (set "S_OBL_V=FAIL") else (set "S_OBL_V=OK")
exit /b 0
:verify_obl_skip
set "S_OBL_V=SKIP"
exit /b 0

:verify_her
if not exist "%ROOT%\envs\heretic\.venv\Scripts\heretic.exe" goto :verify_her_skip
"%ROOT%\envs\heretic\.venv\Scripts\heretic.exe" --help >nul 2>&1
if errorlevel 1 (set "S_HER_V=FAIL") else (set "S_HER_V=OK")
exit /b 0
:verify_her_skip
set "S_HER_V=SKIP"
exit /b 0

:step
echo.
echo ====================================================================
echo ^> %~1
echo ====================================================================
exit /b 0
