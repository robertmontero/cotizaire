@echo off
setlocal EnableExtensions
title Cotizaire
cd /d "%~dp0"

rem ==========================================================================
rem  start_app.bat  -  Inicio completo de Cotizaire. Uselo siempre.
rem
rem    1. Verifica el entorno virtual .venv. Si esta sano, salta al paso 4.
rem    2. instalar_python.bat  = Python 3.11+, lo instala si falta.
rem    3. entorno_virtual.bat  = crea o repara .venv y dependencias.
rem    4. app.bat              = arranca Cotizaire y abre el navegador.
rem
rem  Cada paso se puede ejecutar solo para resolver problemas:
rem    instalar_python.bat     entorno_virtual.bat /recrear
rem    app.bat /consola        stop_app.bat
rem
rem  launch_hidden.vbs lo llama con /oculto, sin ventana. Si hay que instalar
rem  o reparar algo, se abre una ventana visible para mostrar el progreso.
rem ==========================================================================

set "OCULTO=0"
for %%A in (%*) do if /i "%%~A"=="/oculto" set "OCULTO=1"

rem ---- Con doble clic, la ventana queda abierta ante cualquier error
if "%OCULTO%"=="1" goto :inicio
if defined COTIZAIRE_GUARDA goto :inicio
set "COTIZAIRE_GUARDA=1"
cmd /c call "%~f0" %*
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" exit /b 0
echo.
echo  ===========================================================
echo    No se pudo completar el inicio. Codigo %RC%. Opciones:
echo     - Sin Python o falla al instalarlo:  instalar_python.bat
echo     - Errores de dependencias o .venv:   entorno_virtual.bat /recrear
echo     - La app no abre o se cierra:        app.bat /consola
echo    Registros en la carpeta logs
echo  ===========================================================
pause
exit /b %RC%

:inicio
set "VPY=%~dp0.venv\Scripts\python.exe"
if not exist "%~dp0logs" mkdir "%~dp0logs"
set "LOG=%~dp0logs\instalacion.log"
>>"%LOG%" echo %DATE% %TIME% ^| start_app.bat %*

rem ---- Paso 1: entorno virtual
if not exist "%VPY%" goto :preparar
"%VPY%" "%~dp0herramientas\verificar_entorno.py" >nul 2>&1
if errorlevel 1 goto :preparar
goto :arrancar

:preparar
if "%OCULTO%"=="0" goto :preparar_visible
rem Hay que instalar o reparar: se abre una ventana visible con el progreso.
start "Cotizaire - preparacion" cmd /c call "%~f0"
exit /b 0

:preparar_visible
echo.
echo  ===========================================================
echo    COTIZAIRE - Preparando el equipo
echo    Esto solo ocurre la primera vez o si algo debe repararse.
echo  ===========================================================
echo.
echo  Paso 1 de 4: el entorno virtual .venv no esta listo.
echo  Paso 2 de 4: Python
call "%~dp0instalar_python.bat" /auto
if errorlevel 1 goto :fallo
echo.
echo  Paso 3 de 4: entorno virtual y dependencias
call "%~dp0entorno_virtual.bat" /auto
if errorlevel 1 goto :fallo

:arrancar
if "%OCULTO%"=="0" echo.
if "%OCULTO%"=="0" echo  Paso 4 de 4: iniciando Cotizaire
call "%~dp0app.bat" /auto
if errorlevel 1 goto :fallo
if "%OCULTO%"=="1" exit /b 0
echo.
echo  Cotizaire esta abierto en su navegador. Esta ventana se cerrara sola.
timeout /t 5 /nobreak >nul
exit /b 0

:fallo
>>"%LOG%" echo %DATE% %TIME% ^| start_app.bat termino con error
rem En modo oculto, app.ps1 ya mostro el mensaje de error en pantalla.
exit /b 1
