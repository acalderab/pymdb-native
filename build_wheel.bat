@echo off
REM Build a wheel locally on Windows with MSVC.
REM Usage: build_wheel.bat [extra args for python -m build]
setlocal
cd /d "%~dp0"

set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if exist "%VSWHERE%" (
    for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSPATH=%%i"
)
if defined VSPATH (
    call "%VSPATH%\VC\Auxiliary\Build\vcvarsall.bat" x64
) else (
    echo WARNING: Visual Studio with the C++ toolset was not found.
    echo          Assuming a compiler is already available on PATH.
)

python -m build --wheel --no-isolation %*
exit /b %ERRORLEVEL%
