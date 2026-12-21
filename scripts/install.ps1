#Requires -Version 7.0
param([switch]$Packages, [switch]$Check, [string]$Restore, [switch]$DryRun, [string]$Uninstall, [string]$UninstallPreview)
$ErrorActionPreference = 'Stop'
function Write-InstallerEvent {
    param([string]$Event, [string]$Level = 'INFO', [int]$Code = 0)
    if ($env:DT_LOG_FORMAT -ne 'json') { return }
    $record = [ordered]@{
        schema = 1
        timestamp = [DateTimeOffset]::UtcNow.ToString('o')
        run_id = $env:DT_RUN_ID
        level = $Level
        component = 'installer'
        event = $Event
        code = $Code
    }
    try { [Console]::Error.WriteLine(($record | ConvertTo-Json -Compress)) } catch { }
}
function Complete-Installer([int]$Code) {
    if ($Code -eq 0) { Write-InstallerEvent completed } else { Write-InstallerEvent failed ERROR $Code }
    exit $Code
}
if ($env:DT_LOG_FORMAT -eq 'json') { $env:DT_RUN_ID = [guid]::NewGuid().ToString('N') }
trap { Write-InstallerEvent failed ERROR 1; break }
Write-InstallerEvent started
$root = Split-Path $PSScriptRoot
. "$PSScriptRoot/preflight.ps1"
$selectedModes = @($Packages.IsPresent, $Check.IsPresent, [bool]$Restore, $DryRun.IsPresent, [bool]$Uninstall, [bool]$UninstallPreview)
if (@($selectedModes | Where-Object { $_ }).Count -gt 1) { Write-Error 'Choose only one installer mode.' -ErrorAction Continue; Complete-Installer 2 }
if ($Uninstall -or $UninstallPreview) {
    $mode = if ($Uninstall) { "--uninstall" } else { "--uninstall-preview" }
    $chain = if ($Uninstall) { $Uninstall } else { $UninstallPreview }
    & python -B "$PSScriptRoot/configure.py" --home "$HOME" --platform windows --profile "$PROFILE" $mode $chain
    Complete-Installer $LASTEXITCODE
}
if ($Restore) {
    & python -B "$PSScriptRoot/configure.py" --home "$HOME" --platform windows --profile "$PROFILE" --restore "$Restore"
    Complete-Installer $LASTEXITCODE
}
Write-InstallerEvent preflight_started
try {
    Assert-Preflight -Root $root -Packages:$Packages
    if (-not $Packages) { Assert-InstalledTools -Root $root -Check:$Check }
} catch { Write-Error "[PREFLIGHT] $_" -ErrorAction Continue; Write-InstallerEvent preflight_failed ERROR 3; Complete-Installer 3 }
Write-InstallerEvent preflight_completed
if ($Check) { Write-Host '[PREFLIGHT] PASS (config-only mode; no files modified).'; Complete-Installer 0 }
if ($DryRun) {
    & python -B "$PSScriptRoot/configure.py" --home "$HOME" --platform windows --profile "$PROFILE" --dry-run
    Complete-Installer $LASTEXITCODE
}
function Invoke-NativeChecked {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Executable failed: $LASTEXITCODE" }
}
function Refresh-Path {
    $paths = @($env:Path -split ';') + @([Environment]::GetEnvironmentVariable('Path','Machine') -split ';') + @([Environment]::GetEnvironmentVariable('Path','User') -split ';')
    $env:Path = ($paths | Where-Object { $_ } | ForEach-Object { [Environment]::ExpandEnvironmentVariables($_) } | Select-Object -Unique) -join ';'
}
if ($Packages) {
    Write-InstallerEvent provisioning_started
    $packagesToInstall = [ordered]@{'git'='Git.Git'; 'starship'='Starship.Starship'; 'bat'='sharkdp.bat'; 'delta'='dandavison.delta'; 'fzf'='junegunn.fzf'; 'zoxide'='ajeetdsouza.zoxide'}
    foreach ($cmd in $packagesToInstall.Keys) {
        if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
            Write-InstallerEvent winget_install_started
            Invoke-NativeChecked winget @('install','--exact','--id',$packagesToInstall[$cmd],'--source','winget','--accept-package-agreements','--accept-source-agreements')
            Refresh-Path
        }
    }
    if (-not (Get-Module -ListAvailable PSFzf)) {
        Write-InstallerEvent psfzf_install_started
        Install-Module PSFzf -Scope CurrentUser -Force
    }
    & python -c 'import pipx' 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-InstallerEvent pipx_install_started
        Invoke-NativeChecked python @('-m','pip','install','--user','pipx')
    }
    if (-not (Get-Command tldr -ErrorAction SilentlyContinue)) {
        & python -m pipx runpip tldr show tldr 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-InstallerEvent tldr_install_started
            Invoke-NativeChecked python @('-m','pipx','install','tldr')
        }
        Write-InstallerEvent pipx_ensurepath_started
        Invoke-NativeChecked python @('-m','pipx','ensurepath')
        Refresh-Path
    }
}
if ($Packages) {
    Write-InstallerEvent provisioning_completed
    try { Assert-InstalledTools -Root $root } catch { Write-Error "[PREFLIGHT] $_" -ErrorAction Continue; Write-InstallerEvent preflight_failed ERROR 3; Complete-Installer 3 }
}
& python -B "$PSScriptRoot/configure.py" --home "$HOME" --platform windows --profile "$PROFILE"
if ($LASTEXITCODE -ne 0) { Complete-Installer $LASTEXITCODE }
Write-Host 'Restart Windows Terminal. Apply the terminal JSON snippets manually (see docs). Run tldr --update manually if needed.'
Complete-Installer 0
