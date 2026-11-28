@echo off
setlocal EnableExtensions
title Cotizaire - Crear Cotizaire.exe
cd /d "%~dp0"

rem ==========================================================================
rem  crear_exe.bat  -  Genera Cotizaire.exe (se ejecuta UNA vez, en Windows)
rem
rem  1. Busca Python 3.12 o 3.11. Si no hay, usa instalar_python.bat.
rem  2. Crea un entorno aparte (.venv-exe) con lo necesario para empaquetar.
rem  3. Empaqueta con PyInstaller y deja el resultado en la carpeta
rem       Cotizaire_programa\Cotizaire.exe
rem
rem  Ese Cotizaire.exe se copia a cualquier equipo con Windows 10 u 11.
rem  No necesita Python ni internet para funcionar.
rem ==========================================================================

rem ---- Con doble clic, la ventana queda abierta ante cualquier error
if defined COTIZAIRE_GUARDA goto :inicio
set "COTIZAIRE_GUARDA=1"
cmd /c call "%~f0" %*
set "RC=%ERRORLEVEL%"
echo.
if "%RC%"=="0" echo  Listo. Puede cerrar esta ventana.
if not "%RC%"=="0" echo  ** crear_exe.bat termino con errores, codigo %RC%. Revise los mensajes de arriba. **
pause
exit /b %RC%

:inicio
set "LOG=%~dp0logs\crear_exe.log"
set "VENV=%~dp0.venv-exe"
set "VPY=%VENV%\Scripts\python.exe"
set "PYTMP=%TEMP%\cotizaire_exe_py_%RANDOM%.txt"
if not exist "%~dp0logs" mkdir "%~dp0logs"
>>"%LOG%" echo %DATE% %TIME% ^| crear_exe.bat

echo.
echo  ===========================================================
echo    COTIZAIRE - Crear Cotizaire.exe
echo    Tarda entre 3 y 10 minutos la primera vez. Requiere internet.
echo  ===========================================================
echo.

rem ---- 1. Python compatible (3.12 recomendado; 3.11 tambien sirve)
echo  [1/4] Buscando Python 3.12 o 3.11...
set "PYEXE="
where py.exe >nul 2>&1
if errorlevel 1 goto :buscar_carpetas
call :probar py.exe -3.12
if not defined PYEXE call :probar py.exe -3.11
:buscar_carpetas
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" call :probar "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" call :probar "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if defined PYEXE goto :python_ok
echo        No se encontro 3.12 ni 3.11. Se usara instalar_python.bat
call "%~dp0instalar_python.bat" /auto
if errorlevel 1 goto :error_python
set "PYEXE=%COTIZAIRE_PY%"
echo        Aviso: se recomienda Python 3.12 para la ventana propia de Cotizaire.
:python_ok
echo        Python:
"%PYEXE%" -V
>>"%LOG%" echo %DATE% %TIME% ^| Python %PYEXE%

rem ---- 2. Entorno de empaquetado
echo.
echo  [2/4] Preparando el entorno de empaquetado...
if exist "%VPY%" goto :venv_ok
"%PYEXE%" -m venv "%VENV%"
if errorlevel 1 goto :error_venv
:venv_ok
"%VPY%" -m pip install --disable-pip-version-check --upgrade pip >>"%LOG%" 2>&1

echo.
echo  [3/4] Instalando dependencias...
"%VPY%" -m pip install --disable-pip-version-check -r "%~dp0requirements-escritorio.txt"
if errorlevel 1 goto :error_pip

rem ---- 3. Empaquetar
echo.
echo  [4/4] Empaquetando Cotizaire.exe...
if exist "%~dp0build_exe" rmdir /s /q "%~dp0build_exe"
"%VPY%" -m PyInstaller --noconfirm --clean --distpath "%~dp0dist_exe" --workpath "%~dp0build_exe" "%~dp0empaquetado\cotizaire.spec"
if errorlevel 1 goto :error_pyinstaller
if not exist "%~dp0dist_exe\Cotizaire.exe" goto :error_pyinstaller

if not exist "%~dp0Cotizaire_programa" mkdir "%~dp0Cotizaire_programa"
copy /y "%~dp0dist_exe\Cotizaire.exe" "%~dp0Cotizaire_programa\Cotizaire.exe" >nul
copy /y "%~dp0empaquetado\LEEME_PROGRAMA.txt" "%~dp0Cotizaire_programa\LEEME.txt" >nul
>>"%LOG%" echo %DATE% %TIME% ^| Cotizaire.exe creado
echo.
echo  ===========================================================
echo    Cotizaire.exe creado en:
echo    %~dp0Cotizaire_programa
echo  ===========================================================
start "" explorer.exe "%~dp0Cotizaire_programa"
endlocal & exit /b 0

rem ==========================================================================
:probar
%* -c "import sys; sys.exit(0 if sys.version_info[:2] in ((3, 12), (3, 11)) else 1)" >nul 2>&1
if errorlevel 1 goto :eof
%* -c "import sys; print(sys.executable)" >"%PYTMP%" 2>nul
if errorlevel 1 goto :eof
set /p PYEXE=<"%PYTMP%"
del /f /q "%PYTMP%" >nul 2>&1
if not exist "%PYEXE%" set "PYEXE="
goto :eof

:error_python
echo  ERROR: no hay Python disponible. Ejecute instalar_python.bat
goto :fin_error
:error_venv
echo  ERROR: no se pudo crear el entorno .venv-exe. Borre esa carpeta y reintente.
goto :fin_error
:error_pip
echo  ERROR: fallo la instalacion de dependencias. Revise la conexion a internet.
goto :fin_error
:error_pyinstaller
echo  ERROR: PyInstaller no pudo crear Cotizaire.exe. Detalle arriba y en logs.
goto :fin_error
:fin_error
>>"%LOG%" echo %DATE% %TIME% ^| ERROR en crear_exe.bat
echo         Registro: %LOG%
endlocal & exit /b 1
