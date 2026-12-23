#Requires -Version 7.5
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Invoke-H2Compose {
    docker compose --project-name h2evo --file compose.yaml --env-file .env @args
    if ($LASTEXITCODE -ne 0) { throw 'H2Evo Compose operation failed.' }
}
function New-LocalPassword { [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(24)) }
if (!(Test-Path -LiteralPath .env)) {
    $lines = @('DB_NAME=h2evo','DB_USER=h2evo',"DB_PASSWORD=$(New-LocalPassword)",
        "DB_ROOT_PASSWORD=$(New-LocalPassword)",'WP_PORT=8092','WP_TITLE=H2-Evo',
        'WP_ADMIN_USER=h2local',"WP_ADMIN_PASSWORD=$(New-LocalPassword)",'WP_ADMIN_EMAIL=local@example.test')
    [IO.File]::WriteAllLines("$PSScriptRoot\.env",$lines)
}
New-Item -ItemType Directory -Force -Path .local | Out-Null
Invoke-H2Compose config --quiet
Invoke-H2Compose up -d --wait --wait-timeout 160 db wp
Invoke-H2Compose run --rm --no-deps -T wpcli
if (!(Test-Path -LiteralPath .local/mcp.json)) {
    $result = Invoke-H2Compose run --rm --no-deps -T wpcli wp --url=http://127.0.0.1:8092 eval-file /opt/h2evo/create-mcp-credentials.php
    $value = ($result | Select-Object -Last 1) | ConvertFrom-Json
    if ($value.url -cne 'http://127.0.0.1:8092/wp-json/mcp/mcp-adapter-default-server' -or $value.authorization -notlike 'Basic *') { throw 'Unexpected local MCP bootstrap result.' }
    [IO.File]::WriteAllText("$PSScriptRoot\.local\mcp.json", ($value|ConvertTo-Json))
}
if (Test-Path scripts/install-page.php) {
    Invoke-H2Compose run --rm --no-deps -T wpcli wp --url=http://127.0.0.1:8092 eval-file /opt/h2evo/install-page.php
}
Write-Host 'H2Evo local WordPress ready at http://127.0.0.1:8092/'
