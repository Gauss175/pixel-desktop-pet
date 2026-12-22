@echo off
rem Rebuild dist\PixelPet.exe. Requires: pip install PySide6 pyinstaller
setlocal
cd /d "%~dp0.."
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PixelPet ^
  --icon build\icon.ico --version-file build\version_info.txt ^
  --add-data "assets;assets" --distpath dist --workpath build\pyinstaller pet.py
endlocal
