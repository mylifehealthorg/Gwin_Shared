# Supports: any AI coding tool or a plain terminal (PowerShell). Needs Python 3.8 or later and git.
# Rebuild the "Exact rule text" in docs/rules.html. Usage: build-rules-page.ps1 [-Check]
# --check works too. Any other argument is an error, so that a typing error cannot rewrite the page.
[CmdletBinding()]
param(
    [switch]$Check,
    [Parameter(ValueFromRemainingArguments)][string[]]$Extra
)

foreach ($argument in $Extra) {
    if ($argument -cne '--check') {
        Write-Error "Unknown argument: $argument. Usage: build-rules-page.ps1 [-Check]"
        exit 2
    }
    $Check = $true
}

$script = Join-Path $PSScriptRoot 'build-rules-page.py'
$rest = @(if ($Check) { '--check' })

# "py -3" comes first: a bare "python" can be a Microsoft Store stub.
foreach ($candidate in @(@('py', '-3'), @('python3'), @('python'))) {
    $exe = $candidate[0]
    $pre = @($candidate | Select-Object -Skip 1)
    if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
    & $exe @pre -c 'import sys; sys.exit(sys.version_info < (3, 8))' *> $null
    if ($LASTEXITCODE -ne 0) { continue }
    & $exe @pre $script @rest
    exit $LASTEXITCODE
}
Write-Error 'Python 3.8 or later was not found.'
exit 1
