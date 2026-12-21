@echo off
REM Construye Nutrium.exe (un solo archivo) en dist\Nutrium.exe. Requiere Python 3.10+ en Windows.
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% -m venv .venv-build || goto :error
call .venv-build\Scripts\activate.bat
python -m pip install --upgrade pip || goto :error
python -m pip install -r requirements-build.txt || goto :error
pyinstaller --noconfirm --clean --onefile --name Nutrium --add-data "templates;templates" app.py || goto :error
echo.
echo Listo: dist\Nutrium.exe
pause
exit /b 0
:error
echo.
echo ERROR al construir. Revisa los mensajes anteriores.
pause
exit /b 1
