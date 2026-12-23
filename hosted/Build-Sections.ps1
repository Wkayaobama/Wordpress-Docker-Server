#Requires -Version 7.5
[CmdletBinding()]
param([string]$Php='php')
$ErrorActionPreference='Stop'
$dir = Join-Path (Split-Path -Parent $PSScriptRoot) '.local'
& "$PSScriptRoot/Build-Catalogue.ps1" -Php $Php | Out-Null
$pages = Get-Content -LiteralPath "$PSScriptRoot/sections/pages.json" -Raw | ConvertFrom-Json
foreach ($page in $pages.PSObject.Properties.Value) {
    foreach ($asset in $page.features.assets) {
        if ($asset.path -cnotmatch '^\d{4}/\d{2}/[\w.-]+\.(jpg|mp4)$') { throw 'Invalid media filename.' }
        $dest=Join-Path $dir (Split-Path -Leaf $asset.path)
        if (!(Test-Path -LiteralPath $dest)) {
            $uri='https://www.h2-evo.com/wp-content/uploads/'+$asset.path
            Invoke-WebRequest -Uri $uri -MaximumRedirection 0 -OutFile $dest -TimeoutSec 45
        }
    }
}
& $Php -n "$PSScriptRoot/sections/build.php"
if ($LASTEXITCODE) { throw 'Unable to build review pages.' }
