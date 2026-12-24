#Requires -Version 7.0
. (Join-Path $PSScriptRoot 'common.ps1')

$root = Get-ProjectRoot
$cfg = Get-PrEnv
$n8nContainer = if ($cfg['N8N_CONTAINER']) { $cfg['N8N_CONTAINER'] } else { 'n8n' }
$db = if ($cfg['PR_DB']) { $cfg['PR_DB'] } else { 'prreview' }
$dbUser = if ($cfg['PR_DB_USER']) { $cfg['PR_DB_USER'] } else { 'pradmin' }
$net = 'n8n-pr-review-summaries_net'

$netsJson = (Invoke-DockerCmd -Arguments @('inspect', $n8nContainer, '--format', '{{json .NetworkSettings.Networks}}')) -join ''
if ($netsJson -notmatch [regex]::Escape($net)) {
    Invoke-DockerCmd -Arguments @('network', 'connect', $net, $n8nContainer) | Out-Null
    Write-Output "Connected $n8nContainer to $net"
}

$genDir = Join-Path -Path $root -ChildPath 'workflows/.generated'
New-Item -ItemType Directory -Force -Path $genDir | Out-Null
$creds = @(
    @{
        id   = 'prrevpgcred00001'
        name = 'PR Review DB (Project 11)'
        type = 'postgres'
        data = @{
            host                    = 'pr-review-postgres'
            port                    = 5432
            database                = $db
            user                    = $dbUser
            password                = $cfg['PR_DB_PASSWORD']
            ssl                     = 'disable'
            allowUnauthorizedCerts  = $false
            sshTunnel               = $false
            maxConnections          = 20
        }
    },
    @{
        id   = 'prrevsimcred0001'
        name = 'PR Review Simulator Key (Project 11)'
        type = 'httpHeaderAuth'
        data = @{ name = 'X-Sim-Key'; value = $cfg['SIM_API_KEY'] }
    }
)
$credFile = Join-Path $genDir 'credentials.json'
Set-Content -Path $credFile -Value ($creds | ConvertTo-Json -Depth 6) -Encoding UTF8

Invoke-DockerCmd -Arguments @('exec', '-u', 'node', $n8nContainer, 'sh', '-c', 'rm -rf /tmp/pr-review-import && mkdir -p /tmp/pr-review-import && chmod 700 /tmp/pr-review-import') | Out-Null
$dk = Get-DockerCommand
$sendFile = {
    param([string]$LocalPath, [string]$RemoteName)
    $raw = Get-Content -Path $LocalPath -Raw -Encoding UTF8
    if ($dk.Count -eq 2) {
        $raw | & $dk[0] $dk[1] exec -i -u node $n8nContainer sh -c "cat > /tmp/pr-review-import/$RemoteName"
    } else {
        $raw | & $dk[0] exec -i -u node $n8nContainer sh -c "cat > /tmp/pr-review-import/$RemoteName"
    }
}

& $sendFile $credFile 'credentials.json'
$wfFiles = Get-ChildItem -Path (Join-Path $root 'workflows') -Filter '[0-9]*.json' | Sort-Object Name
foreach ($wf in $wfFiles) {
    & $sendFile $wf.FullName $wf.Name
}
Invoke-DockerCmd -Arguments @('exec', '-u', 'node', $n8nContainer, 'n8n', 'import:credentials', '--input=/tmp/pr-review-import/credentials.json') | Out-Null
Remove-Item -Force -Path $credFile

foreach ($wf in $wfFiles) {
    Invoke-DockerCmd -Arguments @('exec', '-u', 'node', $n8nContainer, 'n8n', 'import:workflow', "--input=/tmp/pr-review-import/$($wf.Name)") | Out-Null
}

$publishOrder = @(
    '04-outbox-comment-dispatcher.json',
    '03-diff-redactor-ai-review.json',
    '05-outage-recovery-watchdog.json',
    '06-daily-digest-and-simulator.json',
    '01-github-pr-webhook.json',
    '02-gitlab-mr-webhook.json'
)
foreach ($name in $publishOrder) {
    $wfObj = Get-Content -Path (Join-Path -Path $root -ChildPath ('workflows/' + $name)) -Raw -Encoding UTF8 | ConvertFrom-Json
    Invoke-DockerCmd -Arguments @('exec', '-u', 'node', $n8nContainer, 'n8n', 'publish:workflow', "--id=$($wfObj.id)") | Out-Null
}

Invoke-DockerCmd -Arguments @('exec', '-u', 'node', $n8nContainer, 'rm', '-rf', '/tmp/pr-review-import') | Out-Null
& (Join-Path $PSScriptRoot 'apply-config.ps1')
Invoke-DockerCmd -Arguments @('restart', $n8nContainer) | Out-Null
for ($i = 0; $i -lt 30; $i++) {
    $st = (Invoke-DockerCmd -Arguments @('inspect', $n8nContainer, '--format', '{{.State.Health.Status}}')) -join ''
    if ($st.Trim() -eq 'healthy') { break }
    Start-Sleep -Seconds 2
}
Write-Output 'Workflows imported and published cleanly.'
