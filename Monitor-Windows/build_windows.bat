@echo off
echo ============================================
echo  Building SumarteRed Monitor for Windows
echo ============================================

REM Detect Python command (py launcher vs python vs python3)
set PYTHON=
where py >nul 2>&1 && set PYTHON=py
if "%PYTHON%"=="" where python >nul 2>&1 && set PYTHON=python
if "%PYTHON%"=="" where python3 >nul 2>&1 && set PYTHON=python3

if "%PYTHON%"=="" (
    echo ERROR: Python no encontrado.
    echo Instala Python desde https://python.org y marca "Add to PATH".
    pause
    exit /b 1
)
echo Usando: %PYTHON%
%PYTHON% --version

REM Ensure pip is up to date
%PYTHON% -m pip install --upgrade pip

REM Install runtime dependencies
echo Installing dependencies...
%PYTHON% -m pip install -r requirements.txt
if %ERRORLEVEL% neq 0 ( echo ERROR al instalar dependencias & pause & exit /b 1 )

REM Install PyInstaller
echo Installing PyInstaller...
%PYTHON% -m pip install pyinstaller
if %ERRORLEVEL% neq 0 ( echo ERROR al instalar PyInstaller & pause & exit /b 1 )

REM Check fpcalc.exe is present
if not exist fpcalc.exe (
    echo ERROR: fpcalc.exe not found in project root.
    pause
    exit /b 1
)

REM Build the executable
echo Building executable...
echo.
%PYTHON% -m PyInstaller build.spec --clean --noconfirm
set BUILD_RC=%ERRORLEVEL%

if %BUILD_RC% neq 0 (
    echo ============================================
    echo  BUILD FAILED  ^(exit code %BUILD_RC%^)
    echo  Scroll up para ver el error de PyInstaller.
    echo ============================================
    pause
    exit /b 1
)

echo  Build complete: dist\SumarteRedMonitor.exe

REM ── Inno Setup ────────────────────────────────────────────────────────────
echo.
echo ============================================
echo  Creando instalador con Inno Setup...
echo ============================================

set ISCC=
where iscc >nul 2>&1 && set ISCC=iscc
if "%ISCC%"=="" if exist "C:\Program Files (x86)\Inno Setup 6\iscc.exe" set ISCC=C:\Program Files (x86)\Inno Setup 6\iscc.exe
if "%ISCC%"=="" if exist "C:\Program Files\Inno Setup 6\iscc.exe"       set ISCC=C:\Program Files\Inno Setup 6\iscc.exe

if "%ISCC%"=="" (
    echo ERROR: Inno Setup no encontrado.
    echo Descargalo desde https://jrsoftware.org/isinfo.php
    pause
    exit /b 1
)

"%ISCC%" installer.iss
if %ERRORLEVEL% neq 0 (
    echo ERROR: Inno Setup fallo.
    pause
    exit /b 1
)

echo  Instalador: Output\SumarteRedMonitor_Setup.exe

REM ── Firma con eSigner ─────────────────────────────────────────────────────
echo.
echo ============================================
echo  Firmando instalador...
echo ============================================

if exist sign_installer.bat (
    call sign_installer.bat
) else (
    echo  AVISO: sign_installer.bat no encontrado. Instalador SIN firmar.
)

echo.
echo ============================================
echo  Todo listo.
echo  Instalador: Output\SumarteRedMonitor_Setup.exe
echo ============================================
pause
