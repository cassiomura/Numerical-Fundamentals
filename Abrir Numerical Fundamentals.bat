@echo off
rem Abre o Numerical Fundamentals com duplo clique. Na primeira vez instala o que falta (alguns minutos).
cd /d "%~dp0"

set "ENV=%LOCALAPPDATA%\NumericalFundamentals\venv"
if exist "%ENV%\Scripts\pythonw.exe" (
    start "" "%ENV%\Scripts\pythonw.exe" "run_app.py"
    exit /b 0
)

set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
    python --version >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo Python nao foi encontrado.
    echo Instale o Python 3.11 ou mais novo em https://www.python.org/downloads/
    echo e marque "Add python.exe to PATH" na instalacao. Depois abra este arquivo de novo.
    pause
    exit /b 1
)

echo Primeira execucao: preparando o aplicativo. Aguarde, a janela abrira sozinha.
%PY% run_app.py
if errorlevel 1 pause
