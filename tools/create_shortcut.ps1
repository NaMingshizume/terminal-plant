param(
    [string]$DesktopPath
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$launcherPath = Join-Path $projectRoot 'Start Plant.cmd'
if (-not (Test-Path -LiteralPath $launcherPath -PathType Leaf)) {
    throw 'The launcher is missing.'
}
if (-not $DesktopPath) {
    $DesktopPath = [Environment]::GetFolderPath('Desktop')
    if (-not $DesktopPath) {
        $DesktopPath = Split-Path -Parent (Split-Path -Parent $projectRoot)
    }
}
$resolvedDesktop = (Resolve-Path -LiteralPath $DesktopPath).Path
$shortcutPath = Join-Path $resolvedDesktop '终端盆栽.lnk'
if (Test-Path -LiteralPath $shortcutPath) {
    throw "A shortcut already exists: $shortcutPath. It has been preserved."
}
$shortcutShell = New-Object -ComObject WScript.Shell
$shortcut = $shortcutShell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $env:ComSpec
$shortcut.Arguments = '/d /c ""' + $launcherPath + '""'
$shortcut.WorkingDirectory = $projectRoot
$shortcut.WindowStyle = 1
$shortcut.IconLocation = (Join-Path $projectRoot '.runtime\python.exe') + ',0'
$shortcut.Description = 'Terminal Plant - 一株按现实时间慢慢生长的终端盆栽。'
$shortcut.Save()
$verifiedShortcut = $shortcutShell.CreateShortcut($shortcutPath)
if (-not (Test-Path -LiteralPath $shortcutPath -PathType Leaf) -or
    $verifiedShortcut.WorkingDirectory -ne $projectRoot -or
    $verifiedShortcut.Arguments -ne $shortcut.Arguments) {
    throw 'Shortcut verification failed.'
}
Get-Item -LiteralPath $shortcutPath | Select-Object FullName, Length
Write-Output ('Target: ' + $verifiedShortcut.TargetPath)
Write-Output ('Arguments: ' + $verifiedShortcut.Arguments)
