@echo off
rem Le as cotacoes no portal real. Pode ser agendado no Agendador de Tarefas.
cd /d "%~dp0"
if not exist saida mkdir saida
set PYTHONIOENCODING=utf-8
set PY=python
if exist .venv\Scripts\python.exe set PY=.venv\Scripts\python.exe
echo ==== %date% %time% >> saida\rodadas.log
%PY% robo.py --prio >> saida\rodadas.log 2>&1
set CODIGO=%errorlevel%
echo codigo %CODIGO% >> saida\rodadas.log
exit /b %CODIGO%
