param([switch]$NoBrowser)

$ErrorActionPreference = 'Stop'

$projectRoot = $PSScriptRoot
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command py -ErrorAction Stop }
$siteUrl = 'http://127.0.0.1:8080/'
$adminUrl = 'http://127.0.0.1:8080/admin'

$listener = Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue
if (-not $listener) {
    Start-Process -FilePath $python.Source -ArgumentList @((Join-Path $projectRoot 'app.py')) `
        -WorkingDirectory $projectRoot -WindowStyle Hidden
}

$ready = $false
for ($attempt = 0; $attempt -lt 45; $attempt++) {
    try {
        $response = Invoke-WebRequest -Uri $siteUrl -UseBasicParsing -TimeoutSec 2
        $adminResponse = Invoke-WebRequest -Uri $adminUrl -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200 -and $response.Content -match '<title>VIBE\s*\|' `
                -and $adminResponse.StatusCode -eq 200) {
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 1
    }
}

if (-not $ready) { throw "VIBE did not become ready at $siteUrl. Check that Flask is installed with: python -m pip install -r requirements.txt" }

if (-not $NoBrowser) { Start-Process $siteUrl }
Write-Host "VIBE is running at $siteUrl"
Write-Host "Admin overview: $adminUrl"
