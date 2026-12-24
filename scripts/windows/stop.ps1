#Requires -Version 7.0
. (Join-Path $PSScriptRoot 'common.ps1')
Set-Location (Get-ProjectRoot)
Invoke-DockerCmd -Arguments @('compose', '--profile', 'standalone', 'down') | Out-Null
Write-Output 'Project 11 stack stopped.'
