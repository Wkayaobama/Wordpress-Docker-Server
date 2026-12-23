#Requires -Version 7.5
[CmdletBinding()]
param([string]$Php='php')
$ErrorActionPreference='Stop'
$dir = Join-Path (Split-Path -Parent $PSScriptRoot) '.local'
New-Item -Path $dir -ItemType Directory -Force | Out-Null
$items = Get-Content -LiteralPath "$PSScriptRoot/catalogue/models.json" -Raw | ConvertFrom-Json
foreach($item in $items){
    if ($item.code -notmatch '^KK40[1-4] ' -or $item.image -notmatch '^/wp-content/uploads/[\w./-]+\.jpe?g$') { throw 'Invalid product path.' }
    $dest=Join-Path $dir ($item.code.Substring(0,5)+'.jpg')
    if (!(Test-Path -LiteralPath $dest)) {
        Invoke-WebRequest -Uri ('https://www.h2-evo.com'+$item.image) -MaximumRedirection 0 -OutFile $dest -TimeoutSec 25
    }
}
# These font files are embedded only in the standalone review. The WordPress fragment inherits the site's fonts.
$fonts = Join-Path $dir 'review-fonts.css'
if (!(Test-Path -LiteralPath $fonts)) {
    $fontCss = (Invoke-WebRequest -Uri 'https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Roboto:wght@400;500;600&display=swap' -UserAgent 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36' -TimeoutSec 30).Content
    $latin = [regex]::Matches($fontCss,'/\* latin \*/\s*(@font-face\s*\{[^}]+\})')
    $subset = ($latin | ForEach-Object {$_.Groups[1].Value}) -join [Environment]::NewLine
    if (!$subset) { throw 'Missing Latin font subset.' }
    foreach ($src in ([regex]::Matches($subset,'https://fonts\.gstatic\.com/s/[\w/-]+\.woff2').Value | Sort-Object -Unique)) {
        $data=(Invoke-WebRequest -Uri $src -MaximumRedirection 0 -TimeoutSec 30).Content
        $subset=$subset.Replace($src,'data:font/woff2;base64,'+[Convert]::ToBase64String($data))
    }
    [IO.File]::WriteAllText($fonts,$subset)
}
& $Php -n "$PSScriptRoot/catalogue/build.php"
if ($LASTEXITCODE) { throw 'Unable to build catalogue.' }
Get-Item -LiteralPath "$dir/H2Evo-Catalogue.html","$dir/catalogue.wp.html" | Select-Object Name,Length
