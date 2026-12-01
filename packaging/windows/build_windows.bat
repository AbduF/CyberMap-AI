@echo off
REM ============================================================
REM  CyberMap AI - one-click Windows build (PyInstaller, one file)
REM  Run from the project root:  packaging\windows\build_windows.bat
REM  Result: dist\CyberMapAI.exe  (double-click -> dashboard opens)
REM ============================================================
setlocal
cd /d "%~dp0..\.."

echo [1/4] Creating build venv...
python -m venv .venv-build || goto :err
call .venv-build\Scripts\activate.bat

echo [2/4] Installing dependencies...
python -m pip install --upgrade pip || goto :err
pip install -r requirements.txt pyinstaller || goto :err

echo [3/4] Running test suite...
python -m pytest tests/ -q || goto :err

echo [4/4] Building CyberMapAI.exe ...
pyinstaller packaging\windows\cybermap.spec --noconfirm --clean || goto :err

echo.
echo ============================================================
echo  Build OK: dist\CyberMapAI.exe
echo  Note: keep the exe in its folder on first run (it unpacks
echo  templates/ and static/ into a temp dir automatically).
echo ============================================================
goto :eof

:err
echo BUILD FAILED - see output above.
exit /b 1
