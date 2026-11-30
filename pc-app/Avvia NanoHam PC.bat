@echo off
rem Avvia NanoHam PC (la prima volta installa pyserial)
cd /d "%~dp0"
set PY=python
set PYW=pythonw
where py >nul 2>nul && (set "PY=py -3" & set "PYW=pyw -3")
%PY% -c "import serial" 2>nul || %PY% -m pip install --user -r requirements.txt
start "" %PYW% -m nanoham_pc
