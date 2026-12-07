@echo off
cd /d "%~dp0"
py -3.14 -m pip install pyinstaller
if errorlevel 1 (echo PyInstaller install failed & pause & exit /b 1)
py -3.14 -m unittest discover -s tests -v
if errorlevel 1 (echo Tests failed & pause & exit /b 1)
py -3.14 -m PyInstaller --noconfirm --clean --onefile --windowed --name ChevroletDiagnosticPro run.py
if errorlevel 1 (echo Build failed & pause & exit /b 1)
echo EXE ready: dist\ChevroletDiagnosticPro.exe
pause
