@echo off
REM Alternativa sin .exe: crea el entorno, instala Flask y abre la app en el navegador.
REM Requiere Python 3.10+ instalado (https://www.python.org/downloads/, marca "Add Python to PATH").
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% --version >nul 2>nul || (
  echo No se encontro Python. Instalalo desde https://www.python.org/downloads/ marcando "Add Python to PATH".
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe (
  echo Preparando entorno la primera vez...
  %PY% -m venv .venv || goto :error
)
.venv\Scripts\python.exe -m pip install -q -r requirements.txt || goto :error
.venv\Scripts\python.exe app.py
pause
exit /b 0
:error
echo ERROR al preparar el entorno.
pause
exit /b 1
