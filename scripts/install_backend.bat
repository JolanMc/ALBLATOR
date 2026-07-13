@echo off
rem ==========================================================================
rem  install_backend.bat -- equivalent Windows de install_backend.sh.
rem  Installe l'env d'UN backend (appele par la TUI touche [I], ou a la main) :
rem      scripts\install_backend.bat obliteratus
rem      scripts\install_backend.bat erisforge
rem      scripts\install_backend.bat heretic
rem  Charge d'abord env_setup.bat (miroir HF + index uv) -> firewall-friendly.
rem ==========================================================================
setlocal EnableExtensions

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
cd /d "%ROOT%"

set "METHOD=%~1"
if "%METHOD%"=="" (
  echo usage: install_backend.bat ^<obliteratus^|erisforge^|heretic^>
  exit /b 2
)

if not defined ABLATOR_ENV_LOADED call "%ROOT%\scripts\env_setup.bat"

if /i "%METHOD%"=="obliteratus" goto :pip
if /i "%METHOD%"=="erisforge"   goto :pip
if /i "%METHOD%"=="heretic"     goto :heretic
echo [X] backend inconnu : %METHOD%
exit /b 2

rem --------------------------------------------------------------------------
:pip
rem pip fige + wheels locaux -> .venv-<method>  (deleg. a reinstall_envs.bat)
call "%ROOT%\scripts\reinstall_envs.bat" %METHOD%
set "RC=%ERRORLEVEL%"
goto :done

rem --------------------------------------------------------------------------
:heretic
where uv >nul 2>&1
if errorlevel 1 call :install_uv
where uv >nul 2>&1
if errorlevel 1 (
  echo [X] uv indisponible ^(firewall ?^) -- installe-le via le canal interne, puis relance.
  exit /b 1
)
echo === [heretic] uv sync --project envs\heretic ^(CPU^) ===
uv sync --project "%ROOT%\envs\heretic"
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" echo [OK] heretic -^> %ROOT%\envs\heretic\.venv\Scripts\python.exe
goto :done

rem --------------------------------------------------------------------------
:install_uv
echo -^> uv absent, tentative d'install...
where winget >nul 2>&1 && winget install --id=astral-sh.uv -e --silent >nul 2>&1
where uv >nul 2>&1 && exit /b 0
rem Repli : installeur officiel (peut etre bloque par le firewall).
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" >nul 2>&1
rem uv s'installe generalement sous %USERPROFILE%\.local\bin.
set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.cargo\bin;%PATH%"
exit /b 0

rem --------------------------------------------------------------------------
:done
if "%RC%"=="0" (
  echo [OK] [%METHOD%] installe.
) else (
  echo [X] [%METHOD%] echec ^(rc=%RC%^).
)
exit /b %RC%
