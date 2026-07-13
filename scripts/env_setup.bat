@echo off
rem ==========================================================================
rem  env_setup.bat  -- equivalent Windows de `source scripts/env_setup.sh`.
rem  Charge .env (HF) + index PyPI interne (uv/pip) + CA d'entreprise DANS LA
rem  SESSION cmd COURANTE. A "call"-er (pas double-cliquer) :
rem      call scripts\env_setup.bat
rem
rem  IMPORTANT : ce script N'UTILISE PAS `setlocal` -> les variables posees ici
rem  RESTENT dans la session appelante (comme `source` sous bash). Les autres
rem  .bat le detectent via ABLATOR_ENV_LOADED pour ne pas le rejouer.
rem ==========================================================================

rem Racine du projet = dossier parent de scripts\
for %%I in ("%~dp0..") do set "_ES_ROOT=%%~fI"

rem --- 1. Charger .env (KEY=VALUE ; lignes # ignorees ; commentaire inline retire) --
if exist "%_ES_ROOT%\.env" (
  for /f "usebackq eol=# tokens=1* delims==" %%A in ("%_ES_ROOT%\.env") do call :_es_setvar "%%A" "%%B"
  echo [OK] .env charge : %_ES_ROOT%\.env
) else (
  echo [!] pas de .env -- copie .env.example en .env puis remplis HF_TOKEN.
)

rem --- 2. Aligner l'ancien nom de token attendu par certains outils ----------
if defined HF_TOKEN (
  set "HUGGING_FACE_HUB_TOKEN=%HF_TOKEN%"
  echo [OK] HF_TOKEN present
) else (
  echo [X] HF_TOKEN vide -- modeles gated ^(Qwen3-8B, Ministral-8B^) echoueront a l'auth.
)

rem --- 3. Miroir HF interne + CA d'entreprise --------------------------------
if not defined HF_ENDPOINT goto :_es_ca_done
echo [OK] HF_ENDPOINT=%HF_ENDPOINT% ^(miroir interne^)
set "_ES_CA=%REQUESTS_CA_BUNDLE%"
if not defined _ES_CA set "_ES_CA=%SSL_CERT_FILE%"
if not defined _ES_CA goto :_es_ca_done
if not exist "%_ES_CA%" echo [X] CA bundle introuvable : %_ES_CA% -- SSL verify va echouer.
:_es_ca_done

rem --- 4. Index PyPI interne pour uv (heretic) ET pip ------------------------
rem uv ignore pip.conf : sans index il tape pythonhosted.org (firewall -> reset).
if defined UV_DEFAULT_INDEX goto :_es_idx_done
if defined UV_INDEX_URL goto :_es_idx_done
set "_ES_IDX=%PIP_INDEX_URL%"
if not defined _ES_IDX for /f "delims=" %%i in ('py -3.12 -m pip config get global.index-url 2^>nul') do set "_ES_IDX=%%i"
if not defined _ES_IDX for /f "delims=" %%i in ('python -m pip config get global.index-url 2^>nul') do set "_ES_IDX=%%i"
if not defined _ES_IDX for /f "delims=" %%i in ('pip config get global.index-url 2^>nul') do set "_ES_IDX=%%i"
if not defined _ES_IDX goto :_es_idx_none
set "UV_DEFAULT_INDEX=%_ES_IDX%"
set "UV_INDEX_URL=%_ES_IDX%"
set "PIP_INDEX_URL=%_ES_IDX%"
echo [OK] uv/pip -^> miroir interne : %_ES_IDX%
goto :_es_idx_done
:_es_idx_none
echo [!] aucun index PyPI interne detecte -- uv/pip iront sur PyPI public ^(firewall probable^).
echo     Renseigne UV_DEFAULT_INDEX dans .env ^(URL du miroir Artifactory PyPI^).
:_es_idx_done

rem uv lit le magasin de certificats systeme (CA d'entreprise) au lieu de son bundle.
set "UV_NATIVE_TLS=1"

echo    HF_HOME=%HF_HOME%   HF_HUB_OFFLINE=%HF_HUB_OFFLINE%

rem Marqueur : evite que les autres .bat rejouent env_setup.
set "ABLATOR_ENV_LOADED=1"

rem Nettoyage des variables de travail (les autres persistent, comme `source`).
set "_ES_ROOT="
set "_ES_CA="
set "_ES_IDX="
goto :eof

rem --------------------------------------------------------------------------
rem  Pose UNE variable depuis .env : %1=cle, %2=valeur brute. Retire un
rem  commentaire inline eventuel (` # ...`, comme le shell) + espaces de fin.
:_es_setvar
set "_ES_K=%~1"
set "_ES_V=%~2"
if not defined _ES_V goto :_es_setvar_put
for /f "tokens=1 delims=#" %%c in ("%_ES_V%") do set "_ES_V=%%c"
:_es_setvar_trim
if not defined _ES_V goto :_es_setvar_put
if "%_ES_V:~-1%"==" " (
  set "_ES_V=%_ES_V:~0,-1%"
  goto :_es_setvar_trim
)
:_es_setvar_put
set "%_ES_K%=%_ES_V%"
set "_ES_K="
set "_ES_V="
goto :eof
