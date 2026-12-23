#Requires -Version 7.5
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$PracticeDir,
    [string]$Python = 'python',
    [switch]$Test
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$root = Split-Path -Parent $PSScriptRoot
$localDir = Join-Path $root '.local'
$skill = Join-Path $root '.agents/skills/wordpress-responsive-components/scripts'
if (![IO.Path]::IsPathFullyQualified($PracticeDir)) { throw 'Supply an absolute practice directory.' }
$PracticeDir = [IO.Path]::TrimEndingDirectorySeparator([IO.Path]::GetFullPath($PracticeDir))
if ($PracticeDir -ne (Join-Path $localDir 'wp-lab') -or
    $PracticeDir -match '^\\\\|,') { throw 'Use the local .local/wp-lab directory in this checkout.' }

function Assert-PlainPath([string]$Path, [bool]$Directory = $false) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.PSIsContainer -ne $Directory -or $item.LinkType -or $item.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {
        throw "Unexpected file type or link at $Path"
    }
}

$source = Join-Path $PracticeDir 'components'
$preview = Join-Path $PracticeDir 'preview'
for ($dir = $skill; $dir; $dir = Split-Path -Parent $dir) {
    Assert-PlainPath $dir $true
    if ($dir -eq $root) { break }
}
foreach ($dir in @($localDir, $PracticeDir, $source, $preview)) {
    [void][IO.Directory]::CreateDirectory($dir)
    Assert-PlainPath $dir $true
}
$files = 'build.php', 'components.php', 'components.css', 'content.json'
$present = @($files | Where-Object { Test-Path -LiteralPath (Join-Path $source $_) })
if (!$present.Count) {
    Write-Host "Creating editable copies in $source"
    foreach ($file in $files) { Assert-PlainPath (Join-Path $skill $file) }
    foreach ($file in $files) { [IO.File]::Copy((Join-Path $skill $file), (Join-Path $source $file), $false) }
} elseif ($present.Count -ne $files.Count) {
    throw "Incomplete practice source in $source. Restore the missing files before rebuilding."
}

# Mount just the exercise files. Keep editor backups and the rest of the checkout private.
$mounts = @()
foreach ($file in $files) {
    $path = Join-Path $source $file
    Assert-PlainPath $path
    $mounts += '--mount', "type=bind,src=$path,dst=/src/$file,readonly"
}
$outputs = 'overview.html', 'overview.wp.html', 'catalogue.html', 'catalogue.wp.html'
foreach ($file in $outputs) {
    $path = Join-Path $preview $file
    if (Test-Path -LiteralPath $path) { Assert-PlainPath $path }
}

# Give PHP a fresh output directory and publish only a complete set of regular files.
$stage = Join-Path $PracticeDir ([IO.Path]::GetRandomFileName())
$null = New-Item -ItemType Directory -Path $stage
try {
    Write-Host "Building both pages from $source"
    docker run --rm --network none --pull missing --read-only --cap-drop ALL --security-opt no-new-privileges `
        @mounts --mount "type=bind,src=$stage,dst=/var/www/html" --entrypoint php `
        wordpress:7.1.4-php8.3-apache -n /src/build.php /var/www/html
    if ($LASTEXITCODE) { throw 'Practice build failed. Check the Docker and PHP output above.' }
    foreach ($file in $outputs) { Assert-PlainPath (Join-Path $stage $file) }
    foreach ($file in $outputs) { [IO.File]::Move((Join-Path $stage $file), (Join-Path $preview $file), $true) }
} finally {
    Assert-PlainPath $stage $true
    if ((Get-Item -LiteralPath $stage).Parent.FullName -ne $PracticeDir) { throw 'Unsafe staging directory.' }
    Remove-Item -LiteralPath $stage -Recurse -Force
}
Write-Host "Previews and WordPress fragments saved in $preview"
if ($Test) {
    Write-Host 'Checking the previews in Chrome with Playwright'
    $check = Join-Path $skill 'test_components.py'
    Assert-PlainPath $check
    & $Python -B $check $preview
    if ($LASTEXITCODE) { throw 'Practice checks failed. See the first failure above.' }
    Write-Host 'Both pages passed the Chrome checks.'
}
