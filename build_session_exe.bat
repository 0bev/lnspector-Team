@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo  3EN INSPECT - Session EXE Builder
echo  by:ROITH
echo ==========================================
set /p SESSION_CODE=Paste the NEW one-time session code from the dashboard: 
if "%SESSION_CODE%"=="" (
  echo A session code is required.
  pause
  exit /b 1
)
echo %SESSION_CODE%| findstr /r /i "^[A-Z0-9][A-Z0-9]*$" >nul
if errorlevel 1 (
  echo Session code must contain only letters and numbers.
  pause
  exit /b 1
)
python -m pip install -r requirements.txt
if errorlevel 1 goto fail
python -m pip install pyinstaller pillow
if errorlevel 1 goto fail
python make_icon.py
if errorlevel 1 goto fail
echo SESSION_CODE = "%SESSION_CODE%" > session_config.py
REM Build a transparent onedir bundle without obfuscation or packers.
python -m PyInstaller --noconfirm --clean --noupx --onedir --windowed --name "3EN-INSPECT-%SESSION_CODE%" --icon 3en.ico --add-data "3en.ico;." --add-data "3en.png;." --add-data "3en-inspect-hero.jpg;." --hidden-import session_config inspector_client.py
if errorlevel 1 goto fail
if exist session_config.py del session_config.py
powershell -NoProfile -Command "Compress-Archive -Path 'dist\3EN-INSPECT-%SESSION_CODE%\*' -DestinationPath 'dist\3EN-INSPECT-%SESSION_CODE%.zip' -Force"
if errorlevel 1 goto fail
echo.
echo BUILD COMPLETE:
echo dist\3EN-INSPECT-%SESSION_CODE%\3EN-INSPECT-%SESSION_CODE%.exe
echo Bundle: dist\3EN-INSPECT-%SESSION_CODE%.zip
 echo The session-specific inspection bundle is ready to distribute.
echo Give this EXE only to the device owner for this session.
echo It shows the inspection scope and requires consent before scanning.
pause
exit /b 0
:fail
if exist session_config.py del session_config.py
echo Build failed. Read the error above.
pause
exit /b 1
