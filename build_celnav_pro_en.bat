@echo off
setlocal
chcp 65001 >nul

set "BUILD_DIR=%~dp0"
if "%BUILD_DIR:~-1%"=="\" set "BUILD_DIR=%BUILD_DIR:~0,-1%"

cd /d "%BUILD_DIR%"
if errorlevel 1 (
    echo [ERROR] Cannot switch to build directory: "%BUILD_DIR%"
    pause
    exit /b 1
)

echo [1/3] Using existing project files in "%BUILD_DIR%"...
if not exist "main.py" (
    echo [ERROR] main.py not found in "%BUILD_DIR%". Place this .bat inside CelNAV_Pro_en.
    pause
    exit /b 1
)

echo [2/3] Checking Python 3.11 environment...
py -3.11 --version >nul 2>&1
if errorlevel 1 (
    winget install --id Python.Python.3.11 -e --source winget --accept-package-agreements --accept-source-agreements
    if errorlevel 1 (
        echo [ERROR] Python 3.11 64-bit is required.
        pause
        exit /b 1
    )
)

if exist ".venv_win" rmdir /s /q ".venv_win"
py -3.11 -m venv .venv_win
if errorlevel 1 (
    echo [ERROR] Failed to create .venv_win virtual environment.
    pause
    exit /b 1
)

call ".venv_win\Scripts\activate.bat"
python --version
python -m pip install --upgrade pip
python -m pip install --only-binary=:all: "kivy[base]" pyinstaller
if errorlevel 1 (
    echo [ERROR] Failed to install Kivy or PyInstaller.
    pause
    exit /b 1
)

echo [3/3] Building Windows EXE...
if exist "celnav_pro.spec" (
    python -m PyInstaller --clean --noconfirm celnav_pro.spec
) else (
    python -m PyInstaller --clean --noconfirm --onefile --windowed --name CelNAV_Pro_en main.py
)
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    pause
    exit /b 1
)

echo Done: "%BUILD_DIR%\dist"
if exist "%BUILD_DIR%\dist" explorer "%BUILD_DIR%\dist"
pause