@echo off
python "d:\samsung a12\CarlitoPC\CarlitoKeyboardBridge.py" 2> "d:\samsung a12\CarlitoPC\kbd_err.txt"
if errorlevel 1 (
  type "d:\samsung a12\CarlitoPC\kbd_err.txt"
  pause
)
