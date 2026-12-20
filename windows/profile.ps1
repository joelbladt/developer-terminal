# Loaded via dot sourcing from the current user's PowerShell 7 profile.
$env:VIRTUAL_ENV_DISABLE_PROMPT = '1'
$env:STARSHIP_CONFIG = "$HOME\.config\starship.toml"
$env:FZF_DEFAULT_OPTS = @(
    '--height=40%'
    '--layout=reverse'
    '--border=rounded'
    '--info=inline'
    '--color=fg:#c0caf5,bg:#1a1b26,hl:#7aa2f7'
    '--color=fg+:#c0caf5,bg+:#292e42,hl+:#7dcfff'
    '--color=info:#e0af68,prompt:#9ece6a,pointer:#bb9af7'
    '--color=marker:#9ece6a,spinner:#7dcfff,header:#9aa5ce'
) -join ' '
# Git for Windows includes less; do not add its entire usr/bin directory to PATH.
$gitCommand = Get-Command git.exe -ErrorAction SilentlyContinue
$lessCandidates = @("$env:ProgramFiles\Git\usr\bin\less.exe")
if ($gitCommand) {
    $lessCandidates += Join-Path (Split-Path (Split-Path $gitCommand.Source)) 'usr\bin\less.exe'
}
$lessExe = $lessCandidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
if ($lessExe) {
    $env:BAT_PAGER = '"' + $lessExe + '" -R'
    $env:DELTA_PAGER = $env:BAT_PAGER
    $env:LESSCHARSET = 'utf-8'
    $env:LESSUTFCHARDEF = 'E000-F8FF:p,F0000-FFFFD:p,100000-10FFFD:p'
}
if (Get-Module -ListAvailable PSReadLine) {
    Import-Module PSReadLine
    Set-PSReadLineOption -EditMode Windows -PredictionSource History -PredictionViewStyle InlineView
    Set-PSReadLineKeyHandler -Key Tab -Function MenuComplete
    if ((Get-Command fzf -ErrorAction SilentlyContinue) -and (Get-Module -ListAvailable PSFzf)) {
        Import-Module PSFzf
        Set-PsFzfOption -PSReadlineChordProvider 'Ctrl+t' -PSReadlineChordReverseHistory 'Ctrl+r'
    }
}
if (Get-Command zoxide -ErrorAction SilentlyContinue) {
    Invoke-Expression (zoxide init powershell | Out-String)
}
. "$HOME\.config\developer\aliases.ps1"
if (Get-Command starship -ErrorAction SilentlyContinue) {
    Invoke-Expression (& starship init powershell)
}
