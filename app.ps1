$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$logs = Join-Path $root "logs"
$instance = Join-Path $root "instance"
New-Item -ItemType Directory -Force -Path $logs, $instance | Out-Null
$startupLog = Join-Path $logs "startup.log"
$outLog = Join-Path $logs "server.stdout.log"
$errLog = Join-Path $logs "server.stderr.log"
$pidFile = Join-Path $instance "cotizaire.pid"
$installIdFile = Join-Path $instance "installation.id"
if (!(Test-Path $installIdFile)) { [System.IO.File]::WriteAllText($installIdFile, [guid]::NewGuid().ToString("N")) }
$installId = (Get-Content $installIdFile -Raw).Trim()
$envFile = Join-Path $root ".env"
$preferredPort = 8765
if (Test-Path $envFile) {
    $portLine = Get-Content $envFile | Where-Object { $_ -match '^\s*COTIZAIRE_PORT\s*=' } | Select-Object -Last 1
    if ($portLine -and $portLine -match '^\s*COTIZAIRE_PORT\s*=\s*(\d+)\s*$') {
        $candidatePort = [int]$Matches[1]
        if ($candidatePort -ge 1024 -and $candidatePort -le 65500) { $preferredPort = $candidatePort }
    }
}
$port = $null
$url = $null
function Log([string]$Message) {
    $line = "{0} | {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
    Add-Content -Path $startupLog -Value $line -Encoding UTF8
}
function Test-CotizaireHealth([int]$TestPort) {
    try {
        $r = Invoke-RestMethod -Uri "http://127.0.0.1:$TestPort/health" -TimeoutSec 2
        return ($r.status -eq "ok" -and $r.product_id -eq "cotizaire" -and $r.installation_id -eq $installId)
    } catch { return $false }
}
function Test-PortFree([int]$TestPort) {
    $listener = $null
    try {
        $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Parse("127.0.0.1"), $TestPort)
        $listener.Start()
        return $true
    } catch { return $false }
    finally { if ($listener) { $listener.Stop() } }
}
function Open-App([string]$Address) { Start-Process $Address }
try {
    # Reuse an existing Cotizaire instance on the preferred port instead of starting a duplicate.
    if (Test-CotizaireHealth $preferredPort) {
        Log "Esta instalación de Cotizaire ya estaba iniciada en http://127.0.0.1:$preferredPort; se reutiliza la instancia."
        Open-App "http://127.0.0.1:$preferredPort"
        exit 0
    }

    # Find an available local port so another application cannot block first launch.
    for ($candidate = $preferredPort; $candidate -lt ($preferredPort + 31) -and $candidate -le 65535; $candidate++) {
        if (Test-CotizaireHealth $candidate) {
            Log "Se encontró una instancia Cotizaire activa en el puerto $candidate; se reutiliza."
            Open-App "http://127.0.0.1:$candidate"
            exit 0
        }
        if (Test-PortFree $candidate) { $port = $candidate; break }
    }
    if (!$port) { throw "No se encontró un puerto local disponible entre $preferredPort y $($preferredPort + 30). Cierra aplicaciones locales y vuelve a intentar." }
    $url = "http://127.0.0.1:$port"

    # El entorno lo prepara entorno_virtual.bat; aquí solo se usa.
    $py = Join-Path $root ".venv\Scripts\python.exe"
    if (!(Test-Path $py)) { throw "El entorno virtual .venv no existe. Ejecuta start_app.bat o entorno_virtual.bat." }

    # The selected port is inherited by Pydantic Settings; the app creates an empty SQLite DB on first launch.
    $env:COTIZAIRE_PORT = "$port"
    Log "Iniciando Cotizaire en $url. La base de datos local se crea vacía si aún no existe."
    if (Test-Path $outLog) { Remove-Item $outLog -Force }
    if (Test-Path $errLog) { Remove-Item $errLog -Force }
    $procArgs = @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$port")
    $proc = Start-Process -FilePath $py -ArgumentList $procArgs -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog -PassThru
    Set-Content -Path $pidFile -Value $proc.Id -Encoding ASCII
    $ready = $false
    for ($i=0; $i -lt 60; $i++) {
        Start-Sleep -Milliseconds 500
        if ($proc.HasExited) {
            $stderr = if (Test-Path $errLog) { Get-Content $errLog -Raw } else { "" }
            throw "El servidor terminó durante el arranque. Ejecuta app.bat /consola para ver el detalle.`n$stderr"
        }
        if (Test-CotizaireHealth $port) { $ready = $true; break }
    }
    if (!$ready) { throw "El servidor no respondió en 30 segundos. Consulta logs\server.stderr.log o ejecuta app.bat /consola." }
    Log "Cotizaire disponible en $url (PID $($proc.Id))."
    Open-App $url
} catch {
    Log ("ERROR: " + $_.Exception.Message)
    try {
        Add-Type -AssemblyName System.Windows.Forms
        [System.Windows.Forms.MessageBox]::Show($_.Exception.Message, "Cotizaire - error de inicio", "OK", "Error") | Out-Null
    } catch {}
    exit 1
}
