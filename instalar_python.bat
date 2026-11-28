@echo off
setlocal EnableExtensions
title Cotizaire - Python
cd /d "%~dp0"

rem ==========================================================================
rem  instalar_python.bat  -  PASO 2 de start_app.bat
rem
rem  Busca Python 3.11 o superior. Si no existe, descarga Python oficial de
rem  python.org, verifica la firma digital y lo instala SOLO para el usuario
rem  actual. No requiere administrador.
rem
rem  Uso:
rem    instalar_python.bat          Revisa o instala y muestra el resultado.
rem    instalar_python.bat /auto    Sin pausas. Lo usa start_app.bat.
rem
rem  Al terminar bien deja en COTIZAIRE_PY la ruta completa de python.exe
rem  para quien lo llame con CALL, y sale con codigo 0.
rem ==========================================================================

set "AUTO=0"
for %%A in (%*) do if /i "%%~A"=="/auto" set "AUTO=1"

rem ---- Si se abre con doble clic, la ventana queda abierta ante cualquier error
if "%AUTO%"=="1" goto :inicio
if defined COTIZAIRE_GUARDA goto :inicio
set "COTIZAIRE_GUARDA=1"
cmd /c call "%~f0" %*
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" exit /b 0
echo.
echo  ** instalar_python.bat termino con errores, codigo %RC%. Revise los mensajes de arriba. **
pause
exit /b %RC%

:inicio
set "PY_VERSION=3.12.10"
set "PY_SHORT=312"
set "LOG=%~dp0logs\instalacion.log"
set "PYTMP=%TEMP%\cotizaire_python_%RANDOM%.txt"
if not exist "%~dp0logs" mkdir "%~dp0logs"
call :log "instalar_python.bat %*"

echo.
echo  [Python] Buscando Python 3.11 o superior...
call :buscar_python
if defined PYEXE goto :listo

echo  [Python] No se encontro. Se instalara Python %PY_VERSION%.

rem ---- Arquitectura del equipo
set "ARCH=%PROCESSOR_ARCHITECTURE%"
if defined PROCESSOR_ARCHITEW6432 set "ARCH=%PROCESSOR_ARCHITEW6432%"
set "PY_FILE=python-%PY_VERSION%-amd64.exe"
if /i "%ARCH%"=="ARM64" set "PY_FILE=python-%PY_VERSION%-arm64.exe"
if /i "%ARCH%"=="x86" set "PY_FILE=python-%PY_VERSION%.exe"
set "PY_URL=https://www.python.org/ftp/python/%PY_VERSION%/%PY_FILE%"
set "INSTALLER=%TEMP%\%PY_FILE%"

rem ---- Descarga
echo  [Python] Descargando %PY_URL%
echo           Puede tardar unos minutos segun la conexion...
if exist "%INSTALLER%" del /f /q "%INSTALLER%" >nul 2>&1
where curl.exe >nul 2>&1
if errorlevel 1 goto :descarga_powershell
curl.exe -L --fail --retry 3 --progress-bar -o "%INSTALLER%" "%PY_URL%"
goto :descarga_fin
:descarga_powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; $ProgressPreference='SilentlyContinue'; Invoke-WebRequest -UseBasicParsing -Uri '%PY_URL%' -OutFile '%INSTALLER%'"
:descarga_fin
if not exist "%INSTALLER%" goto :error_descarga
call :log "Descarga completada"

rem ---- Firma digital de la Python Software Foundation
echo  [Python] Verificando firma digital del instalador...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=Get-AuthenticodeSignature -LiteralPath '%INSTALLER%'; if($s.Status -eq 'Valid' -and $s.SignerCertificate.Subject -match 'Python Software Foundation'){exit 0}else{Write-Host ('           Estado de firma: ' + $s.Status); exit 1}"
if errorlevel 1 goto :error_firma
echo  [Python] Firma valida.

rem ---- Instalacion silenciosa por usuario
echo  [Python] Instalando Python %PY_VERSION% para el usuario actual...
start "" /wait "%INSTALLER%" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 InstallLauncherAllUsers=0 Include_pip=1 Include_test=0 Include_doc=0 Shortcuts=1
set "INST_RC=%ERRORLEVEL%"
call :log "Instalador termino con codigo %INST_RC%"
del /f /q "%INSTALLER%" >nul 2>&1

call :buscar_python
if not defined PYEXE goto :error_instalacion

:listo
echo  [Python] Listo:
"%PYEXE%" -V
echo           %PYEXE%
call :log "Python en uso: %PYEXE%"
if "%AUTO%"=="1" goto :salida_ok
echo.
echo  Python esta listo. Siguiente paso: entorno_virtual.bat
echo  o simplemente start_app.bat, que hace todo en orden.
echo.
pause
:salida_ok
endlocal & set "COTIZAIRE_PY=%PYEXE%" & exit /b 0

rem ==========================================================================
rem  Subrutinas
rem ==========================================================================

rem Deja en PYEXE la ruta completa del primer python.exe 3.11+ que funcione.
:buscar_python
set "PYEXE="
where py.exe >nul 2>&1
if errorlevel 1 goto :buscar_carpetas
for %%V in (-3.13 -3.12 -3.11 -3) do if not defined PYEXE call :probar py.exe %%V
:buscar_carpetas
if defined PYEXE goto :eof
for %%D in (Python313 Python312 Python311 Python312-arm64 Python312-32) do if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\%%D\python.exe" call :probar "%LOCALAPPDATA%\Programs\Python\%%D\python.exe"
if defined PYEXE goto :eof
for /f "delims=" %%P in ('where python.exe 2^>nul') do if not defined PYEXE call :probar_ruta "%%P"
goto :eof

rem Ignora el acceso directo de Microsoft Store, que no es un Python real.
:probar_ruta
echo %~1| find /i "WindowsApps" >nul
if not errorlevel 1 goto :eof
call :probar "%~1"
goto :eof

rem Prueba un comando de Python y, si es 3.11+, guarda su ruta real en PYEXE.
:probar
%* -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if errorlevel 1 goto :eof
%* -c "import sys; print(sys.executable)" >"%PYTMP%" 2>nul
if errorlevel 1 goto :eof
set /p PYEXE=<"%PYTMP%"
del /f /q "%PYTMP%" >nul 2>&1
if not exist "%PYEXE%" set "PYEXE="
goto :eof

:log
>>"%LOG%" echo %DATE% %TIME% ^| %~1
goto :eof

rem ==========================================================================
:error_descarga
echo.
echo  [Python] ERROR: no se pudo descargar Python. Revise la conexion a internet
echo           o descargue e instale manualmente: %PY_URL%
call :log "ERROR descarga"
goto :fin_error
:error_firma
echo.
echo  [Python] ERROR: la firma del instalador no es valida. Por seguridad no se instalo.
call :log "ERROR firma"
del /f /q "%INSTALLER%" >nul 2>&1
goto :fin_error
:error_instalacion
echo.
echo  [Python] ERROR: el instalador termino con codigo %INST_RC% pero Python no responde.
echo           Cierre esta ventana, abra una nueva y ejecute de nuevo instalar_python.bat
call :log "ERROR instalacion codigo %INST_RC%"
goto :fin_error

:fin_error
echo           Detalle en: %LOG%
endlocal & exit /b 1
