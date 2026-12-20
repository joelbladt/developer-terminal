# Standalone assertions; no package installation or profile writes.
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/../scripts/preflight.ps1"
function Assert-Rejected([scriptblock]$Action) {
    $rejected = $false
    try { & $Action } catch { $rejected = $true }
    if (-not $rejected) { throw 'Expected preflight rejection.' }
}
$temporary = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $temporary | Out-Null
try {
    Assert-Commands @('pwsh')
    Assert-Rejected { Assert-Commands @('__dt_nonexistent_command__') }
    $file = Join-Path $temporary 'file'
    Set-Content -LiteralPath $file -Value 'unchanged'
    Assert-Destination $file
    Assert-Destination (Join-Path $temporary 'nested/file')
    Assert-Rejected { Assert-Destination $temporary }
    Assert-Rejected { Assert-Destination (Join-Path $file 'child') }
    if (Test-Path (Join-Path $temporary 'nested')) { throw 'Unexpected write.' }
    if ((Get-Content -LiteralPath $file -Raw).Trim() -ne 'unchanged') { throw 'Unexpected file change.' }
    # Isolate the expected nonzero child exit from PowerShell's native error handling.
    $startInfo = [System.Diagnostics.ProcessStartInfo]::new()
    $startInfo.FileName = (Get-Command pwsh -CommandType Application | Select-Object -First 1).Source
    $startInfo.UseShellExecute = $false
    foreach ($argument in @('-NoProfile', '-File', "$PSScriptRoot/../scripts/install.ps1", '-Packages', '-Check')) {
        $startInfo.ArgumentList.Add($argument)
    }
    $process = [System.Diagnostics.Process]::Start($startInfo)
    try {
        $process.WaitForExit()
        if ($process.ExitCode -ne 2) { throw "Conflicting flags must return exit 2; got $($process.ExitCode)." }
    } finally { $process.Dispose() }
    Write-Host 'PASS: PowerShell preflight assertions.'
} finally { Remove-Item -LiteralPath $temporary -Recurse -Force }
exit 0
