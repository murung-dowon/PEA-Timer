@echo off
pip install pyinstaller pystray pillow requests
python -m PyInstaller --onefile --windowed --name "PEATimer" pea_timer_win.py
pause
