@echo off
rem ==========================================================================
rem  install_tui.bat -- installe UNIQUEMENT la TUI ALBLATOR (core) sur Windows.
rem  Etape 1/2. Etape 2 = DANS la TUI, touche [I] pour installer l'env de chaque
rem  methode (erisforge / obliteratus / heretic) a la demande.
rem
rem      scripts\install_tui.bat
rem      bin\alblator.bat ui         REM puis [I] sur une methode, puis [R]
rem
rem  (Version Linux equivalente : scripts/install_tui.sh)
rem ==========================================================================
setlocal EnableExtensions

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
cd /d "%ROOT%"

rem 1. Env HF + index PyPI interne (firewall-friendly).
if not defined ABLATOR_ENV_LOADED call "%ROOT%\scripts\env_setup.bat"

rem 2. Python 3.12.
set "PY=py -3.12"
%PY% --version >nul 2>&1 || set "PY=python"
%PY% --version >nul 2>&1 || (
  echo [X] Python 3.12 introuvable -- installe python.org 3.12 et coche "Add python.exe to PATH".
  exit /b 1
)
%PY% --version

rem 3. venv core (.venv-core) = la maison de la TUI. windows-curses fournit `curses`.
echo === (re)creation de .venv-core (TUI) ===
if exist "%ROOT%\.venv-core" rmdir /s /q "%ROOT%\.venv-core"
%PY% -m venv "%ROOT%\.venv-core" || (echo [X] creation du venv KO & exit /b 1)
"%ROOT%\.venv-core\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
"%ROOT%\.venv-core\Scripts\python.exe" -m pip install windows-curses || (echo [X] windows-curses KO & exit /b 1)

rem 4. Verif : la TUI se lance-t-elle ?
"%ROOT%\.venv-core\Scripts\python.exe" -m ablator --version >nul 2>&1 || (
  echo [X] python -m ablator KO -- verifie que tu es a la racine du repo.
  exit /b 1
)

echo.
echo [OK] TUI installee (etape 1/2).
echo   ^> Lance-la :   bin\alblator.bat ui
echo   ^> DANS la TUI : selectionne une methode puis
echo        [I] installe son env (.venv-methode) -- a la demande, pas tout d'un coup
echo        [R] lance l'ablation
echo     Methodes : erisforge . obliteratus . heretic.
echo.
echo   (Tout installer d'un coup : scripts\bootstrap_windows.bat)
echo.
pause
exit /b 0
