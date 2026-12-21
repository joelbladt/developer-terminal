#Requires -Version 7.0
$ErrorActionPreference = 'Stop'
$tokens = $null
$parseErrors = $null
[void][System.Management.Automation.Language.Parser]::ParseInput(
    'function broken {', [ref]$tokens, [ref]$parseErrors
)
if (-not $parseErrors.Count) { throw 'Invalid PowerShell syntax was accepted.' }
[void][System.Management.Automation.Language.Parser]::ParseInput(
    'function repaired { return 0 }', [ref]$tokens, [ref]$parseErrors
)
if ($parseErrors.Count) { throw 'Repaired PowerShell syntax was rejected.' }
Write-Host 'PASS: PowerShell syntax rejection and repair'
