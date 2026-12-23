#Requires -Version 7.5
<#
.SYNOPSIS
    Start a persistent, local WordPress practice site. Run .\lab.ps1 help for the daily drill.
.EXAMPLE
    .\lab.ps1 start
    .\lab.ps1 build
    .\lab.ps1 apply
    .\lab.ps1 check
    .\lab.ps1 stop
#>
[CmdletBinding()]
param(
    [Parameter(Position=0)]
    [ValidateSet('start','inspect','build','apply','check','open','password','stop','help')]
    [string]$Action='start',
    [string]$Python='python'
)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$false
$work=Join-Path $PSScriptRoot '.local/wp-lab'
if ($Action -eq 'help') {
    Write-Host @'
WordPress practice | PowerShell 7.5 on Windows | http://127.0.0.1:8093
  .\lab.ps1 start      Start or resume. Seed two examples only once.
  .\lab.ps1 inspect    Show the WP-CLI commands, installed versions and page IDs.
  .\lab.ps1 open       Check both pages and open them in Chrome.
  .\lab.ps1 password   Copy the practice password for lab_editor to the clipboard.
  Edit .local\wp-lab\components\content.json and change one card title.
  .\lab.ps1 build      Render both pages and test layouts locally. No CMS changes.
  .\lab.ps1 apply      Rebuild, test and update only the practice Workshop page.
  .\lab.ps1 check      Compare WP-CLI, MCP and guest Chrome at 390 and 1280 px.
  .\lab.ps1 stop       Stop this project's services. Keep your work.
'@
    return
}
if (!$IsWindows) {throw 'This lab uses Windows user protection for its local credentials.'}
if (!(Get-Command $Python -CommandType Application -ErrorAction SilentlyContinue)) {throw 'Install Python 3.10+ or specify -Python.'}
if (!(Get-Command docker -CommandType Application -ErrorAction SilentlyContinue)) {throw 'Docker Desktop with Linux containers is required.'}
foreach ($dir in @((Join-Path $PSScriptRoot '.local'),$work)) {
    if (!(Test-Path -LiteralPath $dir)) {New-Item -ItemType Directory -Path $dir | Out-Null}
    if ((Get-Item -Force -LiteralPath $dir).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Use local project directories without links.'}
}
try {
    $lock=[IO.File]::Open((Join-Path $work 'practice.lock'),'OpenOrCreate','ReadWrite','None')
} catch {throw 'Practice folder unavailable or another lab command is running.'}
try {
    if ($Action -eq 'password') {
        $file=Join-Path $work 'state.dpapi'
        if (!(Test-Path -LiteralPath $file)) {throw 'Start the practice site first.'}
        $private=Get-Content -LiteralPath $file -Raw | ConvertTo-SecureString
        $settings=ConvertFrom-SecureString $private -AsPlainText | ConvertFrom-Json
        if (!$settings.admin) {throw 'Missing practice credentials.'}
        Set-Clipboard -Value $settings.admin
        Write-Host 'Copied the local password for lab_editor. Clear your clipboard after logging in at http://127.0.0.1:8093/wp-admin/'
        return
    }
    & $Python -B -c "import sys, requests, bs4; from playwright.sync_api import BrowserContext; sys.exit(sys.version_info < (3,10) or not hasattr(BrowserContext, 'unroute_all'))"
    if ($LASTEXITCODE) {throw "Use Python 3.10+ with requests, beautifulsoup4 and playwright>=1.41. See lab/README.md."}
    $seed = $Action -eq 'start' -and !(Test-Path -LiteralPath (Join-Path $work 'ready'))
    if ($Action -in 'start','build','apply') {
        if ([IO.DriveInfo]::new([IO.Path]::GetPathRoot($work)).AvailableFreeSpace -lt 2GB) {
            throw 'Low project disk space. Check Docker storage before continuing.'
        }
    }
    if ($seed -or $Action -in 'build','apply') {
        $contextEndpoint = docker context inspect --format '{{.Endpoints.docker.Host}}'
        if ($LASTEXITCODE -or $contextEndpoint -notmatch '^npipe://' -or ($env:DOCKER_HOST -and $env:DOCKER_HOST -notmatch '^npipe://')) {
            throw 'Use your local Docker Desktop context to mount the practice files.'
        }
        Write-Host 'Preparing editable PHP components in .local\wp-lab\components'
        & "$PSScriptRoot/scripts/Build-Practice.ps1" -PracticeDir $work -Python $Python -Test:($Action -ne 'start')
        if ($Action -eq 'build') {return}
    }
    & $Python -B "$PSScriptRoot/lab/practice.py" $Action.ToLowerInvariant()
    if ($LASTEXITCODE) {throw 'Lab paused. Use the diagnostic above. No lab volumes were deleted.'}
    if ($Action -eq 'open') {
        $chrome=Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'
        if (!(Test-Path -LiteralPath $chrome)) {throw 'Use the verified links above in your local Chrome installation.'}
        $review=Get-Content -LiteralPath "$work/report.json" -Raw | ConvertFrom-Json
        $links=@($review.atomic.url,$review.workshop.url)
        foreach ($url in $links) {
            if ($url -cnotmatch '^http://127\.0\.0\.1:8093/[A-Za-z0-9._~%/-]*$') {throw 'Unexpected review URL.'}
        }
        Start-Process -FilePath $chrome -ArgumentList (@('--new-window')+$links)
    }
} finally {
    $lock.Dispose()
}
