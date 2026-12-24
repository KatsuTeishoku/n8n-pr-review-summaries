#Requires -Version 7.0
. (Join-Path $PSScriptRoot 'common.ps1')
$cfg = Get-PrEnv
$mockPort = if ($cfg['MOCK_HOST_PORT']) { $cfg['MOCK_HOST_PORT'] } else { '8101' }
$grafPort = if ($cfg['GRAFANA_HOST_PORT']) { $cfg['GRAFANA_HOST_PORT'] } else { '3003' }
Write-Output "PR Review Inbox: http://127.0.0.1:$mockPort/"
Write-Output "Grafana OSS:     http://127.0.0.1:$grafPort/"
if ($IsWindows) {
    Start-Process "http://127.0.0.1:$mockPort/"
    Start-Process "http://127.0.0.1:$grafPort/"
}
