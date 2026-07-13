@echo off
rem ==========================================================================
rem  reinstall_envs.bat -- equivalent Windows de reinstall_envs.sh.
rem  (Re)cree les venv pip des backends erisforge / obliteratus :
rem      .venv-erisforge\  et  .venv-obliteratus\   (dossier Scripts\ sous Windows)
rem
rem  Adaptation Windows / CPU (choix acte : PC sans GPU) :
rem   - on part des requirements-frozen/<m>.txt (versions figees Linux+CUDA),
rem   - on RETIRE les paquets Linux-only qui n'ont AUCUN wheel Windows :
rem        * triton      (compilateur GPU, Linux only)
rem        * nvidia-*    (runtimes CUDA, tires par torch Linux uniquement)
rem     -> le wheel torch de PyPI sous Windows est deja CPU (pas de nvidia-*).
rem   - le reste des pins est conserve (reproductibilite au mieux).
rem
rem  Usage :
rem      scripts\reinstall_envs.bat                 REM erisforge + obliteratus
rem      scripts\reinstall_envs.bat obliteratus     REM un seul
rem  Pre-requis : Python 3.12 (py -3.12 ou python) + miroir PyPI interne (.env).
rem ==========================================================================
setlocal EnableExtensions EnableDelayedExpansion

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
cd /d "%ROOT%"

rem Env HF + index PyPI interne (indispensable derriere firewall).
if not defined ABLATOR_ENV_LOADED call "%ROOT%\scripts\env_setup.bat"

rem Interpreteur Python 3.12.
set "PY=py -3.12"
%PY% --version >nul 2>&1 || set "PY=python"
%PY% --version >nul 2>&1 || (
  echo [X] Python 3.12 introuvable -- installe-le depuis python.org ^(coche "Add to PATH"^).
  exit /b 1
)

set "TARGETS=%*"
if "%TARGETS%"=="" set "TARGETS=erisforge obliteratus"

set "RC=0"
for %%m in (%TARGETS%) do (
  call :reinstall_one %%m
  if errorlevel 1 set "RC=1"
)

echo.
echo ------------------------------------------------------------
echo Heretic (env uv, GPU-only cote outil) : non gere ici.
echo   -^> scripts\install_backend.bat heretic   ^(uv sync envs\heretic^)
echo ------------------------------------------------------------
echo Termine ^(rc=%RC%^).
exit /b %RC%

rem --------------------------------------------------------------------------
:reinstall_one
set "NAME=%~1"
set "VENV=%ROOT%\.venv-%NAME%"
set "REQ=%ROOT%\requirements-frozen\%NAME%.txt"
set "WREQ=%ROOT%\requirements-frozen\%NAME%.windows.txt"

if not exist "%REQ%" (
  echo [skip] %NAME% : %REQ% absent, ignore.
  exit /b 0
)

echo.
echo === [%NAME%] (re)creation de .venv-%NAME% avec %PY% ===
if exist "%VENV%" rmdir /s /q "%VENV%"
%PY% -m venv "%VENV%" || (echo [X] [%NAME%] creation du venv KO & exit /b 1)
"%VENV%\Scripts\python.exe" -m pip install --upgrade pip wheel >nul || (echo [X] [%NAME%] pip upgrade KO & exit /b 1)

rem Requirements Windows = frozen SANS les lignes Linux-only (triton, nvidia-*).
findstr /v /i /c:"triton" /c:"nvidia-" "%REQ%" > "%WREQ%"

echo === [%NAME%] pip install ^(CPU, sans CUDA ; quelques minutes^) ===
rem --find-links wheels\ : fournit obliteratus (absent de PyPI) + erisforge local.
"%VENV%\Scripts\python.exe" -m pip install --find-links "%ROOT%\wheels" -r "%WREQ%" || (
  echo [X] [%NAME%] pip install KO ^(voir logs ci-dessus^).
  exit /b 1
)
echo [OK] [%NAME%] pret -^> %VENV%\Scripts\python.exe
exit /b 0
