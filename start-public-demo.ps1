# Starts the local Docker stack and a free Cloudflare quick tunnel.
# Keep this window open while the public link is in use.

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)

Write-Host "Starting the Docker stack..." -ForegroundColor Cyan
docker compose up -d

$dir = Join-Path $env:LOCALAPPDATA "pm-platform"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$exe = Join-Path $dir "cloudflared.exe"

if (-not (Test-Path $exe)) {
    Write-Host "Downloading cloudflared..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe" -OutFile $exe -UseBasicParsing
}

Write-Host ""
Write-Host "Opening a public tunnel to http://localhost:3000" -ForegroundColor Green
Write-Host "Copy the https://....trycloudflare.com URL printed below." -ForegroundColor Green
Write-Host "Press Ctrl+C to stop the tunnel." -ForegroundColor Yellow
Write-Host ""

& $exe tunnel --url http://localhost:3000 --no-autoupdate
