#Requires -Version 7.5
[CmdletBinding()]
param([string]$Php='php')
$ErrorActionPreference='Stop'
$root=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$dir=Join-Path $PSScriptRoot 'h2evo-navigation'
$bundle=Join-Path $root '.local/h2evo-navigation.zip'
$names=@('admin.php','h2evo-navigation.php','home.php','menu.css','menu.js','menu.php','plan.php','previews.php','previews.css','previews.js','release.php')
$files=Get-ChildItem -LiteralPath $dir -File
if(Compare-Object $files.Name $names){throw 'Check release file list.'}
foreach($file in $files.Where({$_.Extension -eq '.php'})){
    & $Php -n -l $file.FullName
    if($LASTEXITCODE){throw "PHP lint failed for $($file.Name)"}
}
& $Php -n "$PSScriptRoot/export.php"
if($LASTEXITCODE){throw 'Approved content comparison failed.'}
$stream=[IO.File]::Open($bundle, [IO.FileMode]::Create)
try{
    $zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Create)
    try{
        foreach($name in $names){
            [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,(Join-Path $dir $name),"h2evo-navigation/$name") | Out-Null
        }
    } finally { $zip.Dispose() }
} finally { $stream.Dispose() }
Get-FileHash -LiteralPath $bundle -Algorithm SHA256
