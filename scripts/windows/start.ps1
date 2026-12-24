#Requires -Version 7.0
param([switch]$Standalone)
. (Join-Path $PSScriptRoot 'common.ps1')

$root = Get-ProjectRoot
Set-Location $root
& (Join-Path $PSScriptRoot 'setup.ps1')
$cfg = Get-PrEnv

$composeArgs = @('compose')
if ($Standalone) { $composeArgs += @('--profile', 'standalone') }
$composeArgs += @('up', '-d')
Invoke-DockerCmd -Arguments $composeArgs | Out-Null

foreach ($c in @('pr-review-postgres', 'pr-review-mock-hub', 'pr-review-grafana')) {
    for ($i = 0; $i -lt 30; $i++) {
        $st = (Invoke-DockerCmd -Arguments @('inspect', $c, '--format', '{{.State.Health.Status}}')) -join ''
        if ($st.Trim() -eq 'healthy') { Write-Output "  ${c}: healthy"; break }
        Start-Sleep -Seconds 2
    }
}

& (Join-Path $PSScriptRoot 'import-workflows.ps1')
$mockPort = if ($cfg['MOCK_HOST_PORT']) { $cfg['MOCK_HOST_PORT'] } else { '8101' }
$grafPort = if ($cfg['GRAFANA_HOST_PORT']) { $cfg['GRAFANA_HOST_PORT'] } else { '3003' }
Write-Output "Project 11 stack is UP. Inbox: http://127.0.0.1:$mockPort/ | Grafana: http://127.0.0.1:$grafPort/"
