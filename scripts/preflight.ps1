#Requires -Version 7.0

function Assert-Destination {
    param([Parameter(Mandatory)][string]$Path)
    if (Test-Path -LiteralPath $Path) {
        $item = Get-Item -LiteralPath $Path -Force
        if ($item.PSIsContainer -or $item.IsReadOnly -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Not a writable regular file (or is a reparse point): $Path"
        }
    }
    $parent = Split-Path -Parent $Path
    while (-not (Test-Path -LiteralPath $parent)) {
        $next = Split-Path -Parent $parent
        if (-not $next -or $next -eq $parent) { throw "Cannot resolve destination: $Path" }
        $parent = $next
    }
    if (-not (Test-Path -LiteralPath $parent -PathType Container)) {
        throw "Destination parent is not a directory: $parent"
    }
}

function Assert-Commands {
    param([string[]]$Names)
    $missing = @($Names | Where-Object { -not (Get-Command $_ -ErrorAction SilentlyContinue) })
    if ($missing.Count) { throw "Missing commands: $($missing -join ', ')" }
}

function Assert-Preflight {
    param([string]$Root, [switch]$Packages)
    if (-not $IsWindows -or [Environment]::OSVersion.Version.Build -lt 22000) {
        throw 'Windows 11 and PowerShell 7 are required.'
    }
    if (-not (Test-Path -LiteralPath $HOME -PathType Container)) { throw 'HOME is not a directory.' }
    foreach ($file in @('shared/starship.toml','shared/bat.conf','shared/delta.gitconfig','windows/profile.ps1','windows/aliases.ps1','scripts/configure.py','scripts/transaction.py','scripts/downloads.py','shared/downloads.json')) {
        if (-not (Test-Path -LiteralPath (Join-Path $Root $file) -PathType Leaf)) {
            throw "Missing repository file: $file"
        }
    }
    foreach ($file in @('.config/starship.toml','.config/developer/profile.ps1','.config/developer/aliases.ps1','.gitconfig','.config/git/config')) {
        Assert-Destination (Join-Path $HOME $file)
    }
    Assert-Destination $PROFILE
    $driveRoot = [IO.Path]::GetPathRoot($HOME)
    $drive = [IO.DriveInfo]::new($driveRoot)
    if ($drive.AvailableFreeSpace -lt 100MB) { throw 'At least 100 MiB free in HOME is required (packages may need more).' }
    Assert-Commands @('python')
    & python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 or newer is required.' }
    if ($Packages) {
        Assert-Commands @('winget')
    } else {
        Assert-Commands @('git','starship','bat','delta','fzf','zoxide')
    }
}

function Assert-InstalledTools {
    param([string]$Root, [switch]$Check)
    Assert-Commands @('git','starship','bat','delta','fzf','zoxide')
    & git config --file (Join-Path $Root 'shared/delta.gitconfig') --list | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Invalid bundled Git configuration.' }
    $batPath = & bat --config-dir | Select-Object -First 1
    if ($LASTEXITCODE -ne 0 -or -not $batPath -or -not [IO.Path]::IsPathFullyQualified($batPath)) {
        throw 'Cannot determine absolute bat config directory.'
    }
    Assert-Destination (Join-Path $batPath 'config')
    Assert-Destination (Join-Path $batPath 'themes/tokyonight_night.tmTheme')
    if ($Check) {
        & python -B (Join-Path $Root "scripts/downloads.py") check-theme
        if ($LASTEXITCODE -ne 0) { throw "Pinned theme download verification failed." }
    }
}
