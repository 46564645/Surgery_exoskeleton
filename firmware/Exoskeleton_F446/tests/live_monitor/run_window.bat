@echo off
rem One-click live window. Double-click to open, then tick the confirm box
rem and press the start button. Extra arguments are passed through, e.g.
rem   run_window.bat --duration-ms 20000
setlocal
cd /d "%~dp0..\.."
python tests\live_monitor\s5_live_window.py --port COM10 --duration-ms 40000 %*
endlocal
