@echo off
title Compilar WifiBackup Portable
python -m pip install --upgrade customtkinter pillow pyinstaller
python make_icon.py

python -m PyInstaller --noconfirm --onefile --noconsole --noupx ^
  --collect-all customtkinter ^
  --icon assets\wifibackup.ico ^
  --add-data "assets\wifibackup.ico;assets" ^
  --name WifiBackup ^
  wifi_backup.py

echo.
echo Listo. Ejecutable e icono en: dist\WifiBackup.exe
pause