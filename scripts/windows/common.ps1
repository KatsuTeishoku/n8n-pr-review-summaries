#Requires -Version 7.0
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-ProjectRoot {
    return (Resolve-Path -Path (Join-Path -Path $PSScriptRoot -ChildPath '../..')).Path
}

function Get-PrEnv {
    $root = Get-ProjectRoot
    $envPath = Join-Path $root '.env'
    $map = @{}
    if (Test-Path $envPath) {
        foreach ($line in Get-Content -Path $envPath -Encoding UTF8) {
            $trimmed = $line.Trim()
            if ($trimmed -and -not $trimmed.StartsWith('#') -and $trimmed.Contains('=')) {
                $parts = $trimmed.Split('=', 2)
                $map[$parts[0]] = $parts[1]
            }
        }
    }
    return $map
}

function Get-DockerCommand {
    $null = & docker info 2>$null
    if ($LASTEXITCODE -eq 0) {
        return @('docker')
    }
    return @('sudo', 'docker')
}

function Invoke-DockerCmd {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )
    $dk = Get-DockerCommand
    if ($dk.Count -eq 2) {
        return & $dk[0] $dk[1] @Arguments
    }
    return & $dk[0] @Arguments
}

function Get-RandomHex {
    param([int]$ByteCount = 24)
    $bytes = [byte[]]::new($ByteCount)
    [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
    return ([System.BitConverter]::ToString($bytes) -replace '-', '').ToLowerInvariant()
}

function Get-RandomToken {
    param([int]$ByteCount = 24)
    $bytes = [byte[]]::new($ByteCount)
    [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
    return [Convert]::ToBase64String($bytes).Replace('+', '-').Replace('/', '_').TrimEnd('=')
}

function Get-HmacSha256Hex {
    param(
        [Parameter(Mandatory = $true)][string]$Secret,
        [Parameter(Mandatory = $true)][byte[]]$PayloadBytes
    )
    $hmac = [System.Security.Cryptography.HMACSHA256]::new([System.Text.Encoding]::UTF8.GetBytes($Secret))
    try {
        $hash = $hmac.ComputeHash($PayloadBytes)
        return ([System.BitConverter]::ToString($hash) -replace '-', '').ToLowerInvariant()
    } finally {
        $hmac.Dispose()
    }
}
