@echo off
setlocal EnableExtensions
title Cotizaire - Entorno virtual
cd /d "%~dp0"

rem ==========================================================================
rem  entorno_virtual.bat  -  PASO 3 de start_app.bat
rem
rem  Crea o repara el entorno virtual .venv e instala requirements.txt.
rem  - Si .venv esta sano, no hace nada.
rem  - Si faltan dependencias o cambio requirements.txt, las instala.
rem  - Si .venv esta danado, por ejemplo porque se movio la carpeta o se
rem    desinstalo Python, lo borra y lo crea de nuevo.
rem
rem  Uso:
rem    entorno_virtual.bat            Revisa y repara lo necesario.
rem    entorno_virtual.bat /recrear   Borra .venv y lo crea desde cero.
rem    entorno_virtual.bat /auto      Sin pausas. Lo usa start_app.bat.
rem
rem  Los datos de clientes, cotizaciones y PDF estan en instance y NO se tocan.
rem ==========================================================================

set "AUTO=0"
set "RECREAR=0"
for %%A in (%*) do if /i "%%~A"=="/auto" set "AUTO=1"
for %%A in (%*) do if /i "%%~A"=="/recrear" set "RECREAR=1"

rem ---- Si se abre con doble clic, la ventana queda abierta ante cualquier error
if "%AUTO%"=="1" goto :inicio
if defined COTIZAIRE_GUARDA goto :inicio
set "COTIZAIRE_GUARDA=1"
cmd /c call "%~f0" %*
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" exit /b 0
echo.
echo  ** entorno_virtual.bat termino con errores, codigo %RC%. Revise los mensajes de arriba. **
pause
exit /b %RC%

:inicio
set "VPY=%~dp0.venv\Scripts\python.exe"
set "CHECK=%~dp0herramientas\verificar_entorno.py"
set "LOG=%~dp0logs\instalacion.log"
if not exist "%~dp0logs" mkdir "%~dp0logs"
>>"%LOG%" echo %DATE% %TIME% ^| entorno_virtual.bat %*

echo.
echo  [Entorno] Revisando el entorno virtual .venv...
if "%RECREAR%"=="1" goto :recrear
if exist "%VPY%" goto :verificar
if exist "%~dp0.venv" goto :recrear
goto :crear

:verificar
"%VPY%" "%CHECK%"
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" goto :listo
if "%RC%"=="2" goto :dependencias
if "%RC%"=="3" goto :dependencias
echo  [Entorno] El entorno esta danado o usa una version de Python no soportada.

:recrear
echo  [Entorno] Se reconstruira .venv desde cero. Sus datos no se modifican.
call "%~dp0stop_app.bat" >nul 2>&1
if exist "%~dp0.venv" rmdir /s /q "%~dp0.venv"
if exist "%~dp0.venv" goto :error_borrar

:crear
if defined COTIZAIRE_PY if exist "%COTIZAIRE_PY%" goto :crear_venv
call "%~dp0instalar_python.bat" /auto
if errorlevel 1 goto :error_python
:crear_venv
if not defined COTIZAIRE_PY goto :error_python
echo  [Entorno] Creando .venv con %COTIZAIRE_PY%
"%COTIZAIRE_PY%" -m venv "%~dp0.venv"
if errorlevel 1 goto :error_venv
if not exist "%VPY%" goto :error_venv

:dependencias
rem Si Cotizaire esta abierto sus archivos quedan bloqueados: se detiene antes.
call "%~dp0stop_app.bat" >nul 2>&1
echo  [Entorno] Instalando dependencias de requirements.txt. Requiere internet...
"%VPY%" -m pip --version >nul 2>&1
if errorlevel 1 "%VPY%" -m ensurepip --upgrade
"%VPY%" -m pip install --disable-pip-version-check --upgrade pip >>"%LOG%" 2>&1
"%VPY%" -m pip install --disable-pip-version-check -r "%~dp0requirements.txt"
if not errorlevel 1 goto :marcar
echo  [Entorno] Reintentando sin cache...
"%VPY%" -m pip install --disable-pip-version-check --no-cache-dir -r "%~dp0requirements.txt"
if errorlevel 1 goto :error_pip
:marcar
"%VPY%" "%CHECK%" --marcar >nul
"%VPY%" "%CHECK%"
if errorlevel 1 goto :error_pip

:listo
echo  [Entorno] Listo.
>>"%LOG%" echo %DATE% %TIME% ^| entorno listo
if "%AUTO%"=="1" goto :salida_ok
echo.
echo  El entorno esta listo. Para abrir Cotizaire use start_app.bat o app.bat
echo.
pause
:salida_ok
endlocal & set "COTIZAIRE_PY=%COTIZAIRE_PY%" & exit /b 0

rem ==========================================================================
:error_borrar
echo  [Entorno] ERROR: no se pudo borrar .venv. Cierre Cotizaire con stop_app.bat
echo            y cualquier ventana que use esa carpeta, y vuelva a intentar.
goto :fin_error
:error_python
echo  [Entorno] ERROR: no hay un Python 3.11+ disponible. Ejecute instalar_python.bat
goto :fin_error
:error_venv
echo  [Entorno] ERROR: no se pudo crear .venv. Pruebe: entorno_virtual.bat /recrear
goto :fin_error
:error_pip
echo  [Entorno] ERROR: fallo la instalacion de dependencias. Revise la conexion a
echo            internet y ejecute de nuevo entorno_virtual.bat
goto :fin_error

:fin_error
>>"%LOG%" echo %DATE% %TIME% ^| ERROR en entorno_virtual.bat
echo            Detalle en: %LOG%
endlocal & exit /b 1
