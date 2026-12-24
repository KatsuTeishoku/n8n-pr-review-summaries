#Requires -Version 7.0
. (Join-Path $PSScriptRoot 'common.ps1')

$root = Get-ProjectRoot
$envPath = Join-Path $root '.env'
$examplePath = Join-Path $root '.env.example'

if (Test-Path $envPath) {
    Write-Output '.env already exists (keeping existing secrets).'
    exit 0
}

$lines = Get-Content -Path $examplePath -Encoding UTF8
$out = foreach ($line in $lines) {
    $l = $line
    if ($l -match 'REPLACE_WITH_32_CHAR_SECRET') { $l = $l -replace 'REPLACE_WITH_32_CHAR_SECRET', (Get-RandomToken -ByteCount 24) }
    if ($l -match 'REPLACE_WITH_24_CHAR_SECRET') { $l = $l -replace 'REPLACE_WITH_24_CHAR_SECRET', (Get-RandomToken -ByteCount 18) }
    if ($l -match 'REPLACE_WITH_64_HEX_CHARS') { $l = $l -replace 'REPLACE_WITH_64_HEX_CHARS', (Get-RandomHex -ByteCount 32) }
    if ($l -match 'REPLACE_WITH_48_HEX_CHARS') { $l = $l -replace 'REPLACE_WITH_48_HEX_CHARS', (Get-RandomHex -ByteCount 24) }
    $l
}
Set-Content -Path $envPath -Value $out -Encoding UTF8
Write-Output 'Generated .env with CSPRNG secrets.'
