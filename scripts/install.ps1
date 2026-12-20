#Requires -Version 7.0
param([switch]$Packages, [switch]$Check)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
. "$PSScriptRoot/preflight.ps1"
if ($Packages -and $Check) { Write-Error 'Choose -Packages or -Check, not both.' -ErrorAction Continue; exit 2 }
try {
    Assert-Preflight -Root $root -Packages:$Packages
    if (-not $Packages) { Assert-InstalledTools -Root $root }
} catch { Write-Error "[PREFLIGHT] $_" -ErrorAction Continue; exit 3 }
if ($Check) { Write-Host '[PREFLIGHT] PASS (config-only mode; no files modified).'; exit 0 }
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
    $packagesToInstall = [ordered]@{'git'='Git.Git'; 'starship'='Starship.Starship'; 'bat'='sharkdp.bat'; 'delta'='dandavison.delta'; 'fzf'='junegunn.fzf'; 'zoxide'='ajeetdsouza.zoxide'}
    foreach ($cmd in $packagesToInstall.Keys) {
        if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
            Invoke-NativeChecked winget @('install','--exact','--id',$packagesToInstall[$cmd],'--source','winget','--accept-package-agreements','--accept-source-agreements')
            Refresh-Path
        }
    }
    if (-not (Get-Module -ListAvailable PSFzf)) { Install-Module PSFzf -Scope CurrentUser -Force }
    Invoke-NativeChecked python @('-m','pip','install','--user','pipx')
    Invoke-NativeChecked python @('-m','pipx','ensurepath')
    Refresh-Path
    Invoke-NativeChecked python @('-m','pipx','install','tldr')
}
if ($Packages) {
    try { Assert-InstalledTools -Root $root } catch { Write-Error "[PREFLIGHT] $_" -ErrorAction Continue; exit 3 }
}
$backup = Join-Path $HOME ('.developer-terminal-backup-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $backup | Out-Null
function Save-Existing([string]$Path, [string]$Name) {
    if (Test-Path -LiteralPath $Path -PathType Leaf) {
        $target = Join-Path $backup $Name
        New-Item -ItemType Directory -Path (Split-Path $target) -Force | Out-Null
        Copy-Item -LiteralPath $Path -Destination $target
    }
}
function Install-Config([string]$Source, [string]$Destination, [string]$BackupName) {
    Save-Existing $Destination $BackupName
    New-Item -ItemType Directory -Path (Split-Path $Destination) -Force | Out-Null
    Copy-Item -LiteralPath $Source -Destination $Destination -Force
}
Install-Config "$root/shared/starship.toml" "$HOME/.config/starship.toml" 'config/starship.toml'
Install-Config "$root/windows/profile.ps1" "$HOME/.config/developer/profile.ps1" 'config/developer/profile.ps1'
Install-Config "$root/windows/aliases.ps1" "$HOME/.config/developer/aliases.ps1" 'config/developer/aliases.ps1'
Save-Existing $PROFILE 'powershell/profile.ps1'
$profileText = if (Test-Path -LiteralPath $PROFILE) { Get-Content -LiteralPath $PROFILE -Raw } else { '' }
foreach ($label in @('Starship Prompt','Pager Configuration','Developer CLI','Developer Aliases','Developer Terminal')) {
    $profileText = [regex]::Replace($profileText, "(?ms)^# >>> $label >>>[^\r\n]*\r?\n.*?^# <<< $label <<<[^\r\n]*\r?\n?", '')
}
$block = @'
# >>> Developer Terminal >>>
. "$HOME/.config/developer/profile.ps1"
# <<< Developer Terminal <<<
'@
New-Item -ItemType Directory -Path (Split-Path $PROFILE) -Force | Out-Null
Set-Content -LiteralPath $PROFILE -Value (([string]$profileText).TrimEnd() + "`n`n" + $block) -Encoding utf8
$batDir = (& bat --config-dir | Select-Object -First 1).Trim()
if ($LASTEXITCODE -ne 0 -or -not $batDir) { throw 'bat config directory lookup failed' }
$theme = Join-Path $batDir 'themes/tokyonight_night.tmTheme'
Save-Existing $theme 'bat/themes/tokyonight_night.tmTheme'
New-Item -ItemType Directory -Path (Split-Path $theme) -Force | Out-Null
$tmp = New-TemporaryFile
try {
    Invoke-WebRequest 'https://raw.githubusercontent.com/folke/tokyonight.nvim/main/extras/sublime/tokyonight_night.tmTheme' -OutFile $tmp.FullName
    [xml]$themeXml = Get-Content -LiteralPath $tmp.FullName -Raw
    if ($themeXml.DocumentElement.Name -ne 'plist') { throw 'Invalid theme file' }
    Copy-Item -LiteralPath $tmp.FullName -Destination $theme -Force
} finally { Remove-Item -LiteralPath $tmp.FullName -Force }
Install-Config "$root/shared/bat.conf" (Join-Path $batDir 'config') 'bat/config'
Invoke-NativeChecked bat @('cache','--build')
Save-Existing "$HOME/.gitconfig" 'git/gitconfig'
Save-Existing "$HOME/.config/git/config" 'git/xdg-config'
$entries = & git config --file "$root/shared/delta.gitconfig" --list
if ($LASTEXITCODE -ne 0) { throw 'Cannot parse delta config' }
foreach ($entry in $entries) {
    $pair = $entry -split '=', 2
    Invoke-NativeChecked git @('config','--global','--replace-all',$pair[0],$pair[1])
}
if (Get-Command tldr -ErrorAction SilentlyContinue) { & tldr --update; if ($LASTEXITCODE -ne 0) { Write-Warning 'Retry tldr --update manually.' } }
Write-Host "Done. Local backup: $backup"
Write-Host 'Restart Windows Terminal. Apply the terminal JSON snippets manually (see docs).'
