#Requires -Version 7.5
[CmdletBinding()]
param([string]$Php='php')
$ErrorActionPreference='Stop'
$base = Join-Path (Split-Path -Parent $PSScriptRoot) '.local'
$site = Join-Path $base 'site'
& "$PSScriptRoot/Build-Sections.ps1" -Php $Php
New-Item -ItemType Directory -Path $site -Force | Out-Null
$pages = Get-Content -LiteralPath "$PSScriptRoot/sections/pages.json" -Raw | ConvertFrom-Json
$services = Get-Content -LiteralPath "$PSScriptRoot/site/services.json" -Raw | ConvertFrom-Json
$media = @('/wp-content/uploads/2023/04/h22.png','/wp-content/uploads/2023/04/h2.png','/wp-content/uploads/2023/04/jong-marshes-79mNMAvSORg-unsplash.jpg')
$media += $services.PSObject.Properties.Value.image
$media += (Get-Content -LiteralPath "$PSScriptRoot/site/biography.json" -Raw | ConvertFrom-Json).portrait
foreach ($page in $pages.PSObject.Properties.Value) {
    foreach ($asset in $page.features.assets) { $media += '/wp-content/uploads/'+$asset.path }
}
foreach ($path in ($media | Sort-Object -Unique)) {
    if ($path -notmatch '^/wp-content/uploads/\d{4}/\d{2}/[\w.-]+\.(?:png|jpe?g|mp4|webp)$') { throw 'Invalid media path.' }
    $file=Join-Path $base (Split-Path -Leaf $path)
    if (!(Test-Path -LiteralPath $file)) {
        Invoke-WebRequest -Uri ('https://www.h2-evo.com'+$path) -MaximumRedirection 0 -OutFile $file -TimeoutSec 45
    }
    Copy-Item -LiteralPath $file -Destination $site
}
foreach ($model in 'KK401','KK402','KK403','KK404') {
    Copy-Item -LiteralPath "$base/$model.jpg" -Destination $site
}
& $Php -n "$PSScriptRoot/site/build.php"
if ($LASTEXITCODE) { throw 'Site preview build failed.' }
Write-Output "Review pages and WordPress blocks are ready in $site"
