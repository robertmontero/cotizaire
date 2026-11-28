$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pidFile = Join-Path $root "instance\cotizaire.pid"
if (!(Test-Path $pidFile)) { Write-Output "No hay un PID registrado de Cotizaire."; exit 0 }
try { $serverPid = [int](Get-Content $pidFile -Raw).Trim() } catch { Remove-Item $pidFile -Force; exit 0 }
$proc = Get-CimInstance Win32_Process -Filter "ProcessId = $serverPid" -ErrorAction SilentlyContinue
if ($proc -and $proc.CommandLine -match "uvicorn.*app\.main:app") {
    Stop-Process -Id $serverPid -Force
    Write-Output "Cotizaire se ha detenido."
} else {
    Write-Output "El PID ya no corresponde al servidor Cotizaire; no se terminó ningún otro proceso."
}
Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
