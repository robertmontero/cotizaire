@echo off
setlocal EnableExtensions
title Cotizaire - Aplicacion
cd /d "%~dp0"

rem ==========================================================================
rem  app.bat  -  PASO 4 de start_app.bat
rem
rem  Arranca Cotizaire con el entorno .venv ya preparado.
rem
rem  Uso:
rem    app.bat            Arranca en segundo plano y abre el navegador.
rem    app.bat /consola   Arranca en ESTA ventana mostrando los mensajes del
rem                       servidor. Sirve para ver errores. Ctrl+C detiene.
rem    app.bat /auto      Sin pausas ni verificacion previa. Lo usa start_app.bat.
rem ==========================================================================

set "AUTO=0"
set "CONSOLA=0"
for %%A in (%*) do if /i "%%~A"=="/auto" set "AUTO=1"
for %%A in (%*) do if /i "%%~A"=="/consola" set "CONSOLA=1"

rem ---- Si se abre con doble clic, la ventana queda abierta ante cualquier error
if "%AUTO%"=="1" goto :inicio
if defined COTIZAIRE_GUARDA goto :inicio
set "COTIZAIRE_GUARDA=1"
cmd /c call "%~f0" %*
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" exit /b 0
echo.
echo  ** app.bat termino con errores, codigo %RC%. Revise los mensajes de arriba. **
pause
exit /b %RC%

:inicio
set "VPY=%~dp0.venv\Scripts\python.exe"
if not exist "%~dp0logs" mkdir "%~dp0logs"
if not exist "%VPY%" goto :sin_entorno
if "%AUTO%"=="1" goto :arrancar
echo.
echo  [App] Verificando el entorno...
"%VPY%" "%~dp0herramientas\verificar_entorno.py"
if errorlevel 1 goto :sin_entorno

:arrancar
if "%CONSOLA%"=="1" goto :consola
echo  [App] Iniciando Cotizaire...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0app.ps1"
if errorlevel 1 goto :error_app
endlocal & exit /b 0

:error_app
echo  [App] No se pudo iniciar. Revise logs\startup.log y logs\server.stderr.log
echo        o ejecute: app.bat /consola
endlocal & exit /b 1

:consola
set "PORT=8765"
if defined COTIZAIRE_PORT set "PORT=%COTIZAIRE_PORT%"
call "%~dp0stop_app.bat" >nul 2>&1
echo.
echo  [App] Modo consola en http://127.0.0.1:%PORT%   Ctrl+C para detener.
echo.
start "" /b powershell.exe -NoProfile -Command "Start-Sleep -Seconds 4; Start-Process 'http://127.0.0.1:%PORT%'"
"%VPY%" -m uvicorn app.main:app --host 127.0.0.1 --port %PORT% --log-level info
echo.
echo  [App] El servidor se detuvo.
pause
endlocal & exit /b 0

:sin_entorno
echo.
echo  [App] El entorno virtual no esta listo.
echo        Ejecute entorno_virtual.bat para repararlo, o start_app.bat que hace todo.
endlocal & exit /b 2
