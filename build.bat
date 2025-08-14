@echo off
echo Building USDT Converter...
echo.

REM Clean previous builds
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist __pycache__ rmdir /s /q __pycache__

echo Installing dependencies...
pip install -r requirements.txt --quiet

echo.
echo Compiling Python files...
python -m py_compile main.py

echo.
echo Creating executable...
pyinstaller build.spec --clean --noconfirm

if exist dist\USDT_Converter.exe (
    echo.
    echo Build successful!
    echo Executable created: dist\USDT_Converter.exe
) else (
    echo.
    echo Build failed!
    exit /b 1
)

echo.
echo Build complete!
pause