#Requires -Version 7.5
[CmdletBinding()]
param(
    [string]$Php = 'php',
    [string]$Python = 'python',
    [string]$Data = (Join-Path $PSScriptRoot '../assets/example.json'),
    [string]$Contract = (Join-Path $PSScriptRoot '../assets/layout.json'),
    [string]$OutDir = '.local/site-delivery',
    [switch]$Screenshots
)
# A local example only. All inputs are files and no WordPress credentials are needed.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$directory = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutDir)
if ($directory.StartsWith('\\') -or $directory.StartsWith('//')) { throw 'Choose local output storage.' }
foreach ($path in @($Data, $Contract)) {
    if ($path -match '://|^(\\\\|//)' -or !(Test-Path -LiteralPath $path -PathType Leaf)) {
        throw 'Supply local JSON files for -Data and -Contract.'
    }
}
$preview = Join-Path $directory 'preview.html'
$block = Join-Path $directory 'block.wp.html'
$inventory = Join-Path $directory 'inventory.json'
$report = Join-Path $directory 'layout.json'
foreach ($path in @($Data, $Contract)) {
    if ((Resolve-Path -LiteralPath $path).Path -in @($preview, $block, $inventory, $report)) {
        throw 'Keep source data and contracts outside the generated files.'
    }
}
function Get-PreviewHashes {
    & $Php -n (Join-Path $PSScriptRoot 'render.php') $Data $directory | Out-Host
    if ($LASTEXITCODE) { throw 'PHP preview generation failed.' }
    (Get-FileHash -LiteralPath $preview,$block -Algorithm SHA256).Hash -join ','
}
$first = Get-PreviewHashes
if ($first -cne (Get-PreviewHashes)) { throw 'Two renders produced different files.' }
& $Python -B (Join-Path $PSScriptRoot 'inventory.py') $preview --out $inventory
if ($LASTEXITCODE) { throw 'HTML inventory failed.' }
$structure = Get-Content -LiteralPath $inventory -Raw | ConvertFrom-Json
if ($structure.duplicateIdCount -or $structure.landmarks.h1 -ne 1 -or $structure.links.preview) {
    throw 'Review duplicate IDs, the main heading and preview links.'
}
$flags = @($preview, '--contract', $Contract, '--out', $report)
if ($Screenshots) { $flags += @('--screenshots', (Join-Path $directory 'screens')) }
& $Python -B (Join-Path $PSScriptRoot 'measure_layout.py') @flags
if ($LASTEXITCODE -eq 1) { throw "Layout violations. Inspect $report" }
if ($LASTEXITCODE) { throw 'Layout execution failed. Discard any previous report.' }
$result = Get-Content -LiteralPath $report -Raw | ConvertFrom-Json
if (!$result.ok -or !$result.pages.Count) { throw 'No passing layout result.' }
[pscustomobject]@{
    Widths = $result.pages.width -join ', '
    Preview = $preview
    WordPressBlock = $block
    Inventory = $inventory
    Measurements = $report
}
