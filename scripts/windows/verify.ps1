#Requires -Version 7.0
. (Join-Path $PSScriptRoot 'common.ps1')

$cfg = Get-PrEnv
$db = if ($cfg['PR_DB']) { $cfg['PR_DB'] } else { 'prreview' }
$n8nContainer = if ($cfg['N8N_CONTAINER']) { $cfg['N8N_CONTAINER'] } else { 'n8n' }
$base = if ($cfg['N8N_WEBHOOK_BASE']) { $cfg['N8N_WEBHOOK_BASE'] } else { 'https://localhost:8443' }
$base = $base.TrimEnd('/')
$mockPort = if ($cfg['MOCK_HOST_PORT']) { $cfg['MOCK_HOST_PORT'] } else { '8101' }
$grafPort = if ($cfg['GRAFANA_HOST_PORT']) { $cfg['GRAFANA_HOST_PORT'] } else { '3003' }
$ghSecret = $cfg['GITHUB_WEBHOOK_SECRET']
$glToken = $cfg['GITLAB_WEBHOOK_TOKEN']
$grafDbPw = $cfg['GRAFANA_DB_PASSWORD']

$pass = 0
$fail = 0
function Test-Check {
    param([string]$Label, [bool]$Condition)
    if ($Condition) {
        Write-Output "[PASS] $Label"
        $script:pass++
    } else {
        Write-Output "[FAIL] $Label"
        $script:fail++
    }
}

Test-Check '01. pr-review-postgres healthy' (((Invoke-DockerCmd -Arguments @('inspect', 'pr-review-postgres', '--format', '{{.State.Health.Status}}')) -join '').Trim() -eq 'healthy')
Test-Check '02. pr-review-mock-hub healthy' (((Invoke-DockerCmd -Arguments @('inspect', 'pr-review-mock-hub', '--format', '{{.State.Health.Status}}')) -join '').Trim() -eq 'healthy')
Test-Check '03. pr-review-grafana healthy' (((Invoke-DockerCmd -Arguments @('inspect', 'pr-review-grafana', '--format', '{{.State.Health.Status}}')) -join '').Trim() -eq 'healthy')
Test-Check '04. n8n container healthy' (((Invoke-DockerCmd -Arguments @('inspect', $n8nContainer, '--format', '{{.State.Health.Status}}')) -join '').Trim() -eq 'healthy')

$mockHealth = Invoke-RestMethod -Uri "http://127.0.0.1:$mockPort/health" -TimeoutSec 10
Test-Check '05. Mock PR Hub /health responds ok' ($mockHealth.ok -eq $true)

$grafHealth = Invoke-RestMethod -Uri "http://127.0.0.1:$grafPort/api/health" -TimeoutSec 10
Test-Check '06. Grafana /api/health responds ok' ($grafHealth.database -eq 'ok')

$grafDash = Invoke-RestMethod -Uri "http://127.0.0.1:$grafPort/api/dashboards/uid/pr-review-summaries-v1" -TimeoutSec 10
Test-Check '07. Grafana dashboard provisioned' ($grafDash.dashboard.title -like '*AI Pull Request Review*')

$roOk = $false
try {
    $null = Invoke-DockerCmd -Arguments @('exec', '-e', "PGPASSWORD=$grafDbPw", 'pr-review-postgres', 'psql', '-U', 'grafana_ro', '-d', $db, '-tAc', 'SELECT total_prs FROM pr_review.v_kpis;')
    $roOk = ($LASTEXITCODE -eq 0)
} catch { $roOk = $false }
Test-Check '08. grafana_ro can read v_kpis' $roOk

$ts = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$ghObj = @{
    action       = 'opened'
    repository   = @{ full_name = 'acme/pwsh-verify' }
    pull_request = @{
        number   = 9101
        title    = 'PowerShell 7 verification PR'
        html_url = 'https://github.com/acme/pwsh-verify/pull/9101'
        user     = @{ login = 'jhaycee' }
        head     = @{ sha = ('{0:x8}cc11' -f $ts); ref = 'feat/pwsh' }
        base     = @{ ref = 'main' }
    }
    inline_diff  = "diff --git a/src/pwsh.py b/src/pwsh.py`n+++ b/src/pwsh.py`n+TOKEN = 'ghp_1234567890abcdefghij123456'`n"
}
$ghJson = $ghObj | ConvertTo-Json -Depth 6 -Compress
$ghBytes = [System.Text.Encoding]::UTF8.GetBytes($ghJson)
$ghSig = 'sha256=' + (Get-HmacSha256Hex -Secret $ghSecret -PayloadBytes $ghBytes)

$ghResp = Invoke-RestMethod -Uri "$base/webhook/pr-github" -Method Post -Body $ghJson -ContentType 'application/json' -Headers @{
    'X-Hub-Signature-256' = $ghSig
    'X-GitHub-Delivery'   = "pwsh-gh-$ts"
} -SkipCertificateCheck -TimeoutSec 20
Test-Check '09. Valid GitHub PR webhook -> 200 + queued' ($ghResp.ok -eq $true -and $ghResp.queued -eq $true)

$badStatus = 0
try {
    $null = Invoke-WebRequest -Uri "$base/webhook/pr-github" -Method Post -Body $ghJson -ContentType 'application/json' -Headers @{
        'X-Hub-Signature-256' = ('sha256=' + ('0' * 64))
        'X-GitHub-Delivery'   = "pwsh-gh-bad-$ts"
    } -SkipCertificateCheck -TimeoutSec 15
} catch {
    if ($_.Exception.Response) { $badStatus = [int]$_.Exception.Response.StatusCode }
}
Test-Check '10. Tampered GitHub signature -> 401' ($badStatus -eq 401)

$glObj = @{
    object_kind       = 'merge_request'
    project           = @{ path_with_namespace = 'acme/pwsh-gitlab' }
    user              = @{ username = 'jhaycee' }
    object_attributes = @{
        iid           = 9102
        title         = 'PowerShell 7 GitLab MR'
        source_branch = 'fix/docs'
        target_branch = 'main'
        url           = 'https://gitlab.com/acme/pwsh-gitlab/-/merge_requests/9102'
        last_commit   = @{ id = ('{0:x8}dd22' -f $ts) }
    }
    inline_diff       = "diff --git a/docs/note.md b/docs/note.md`n+++ b/docs/note.md`n+Added docs.`n"
}
$glJson = $glObj | ConvertTo-Json -Depth 6 -Compress
$glResp = Invoke-RestMethod -Uri "$base/webhook/pr-gitlab" -Method Post -Body $glJson -ContentType 'application/json' -Headers @{
    'X-Gitlab-Token'      = $glToken
    'X-Gitlab-Event-UUID' = "pwsh-gl-$ts"
} -SkipCertificateCheck -TimeoutSec 20
Test-Check '11. Valid GitLab MR webhook -> 200 + queued' ($glResp.ok -eq $true -and $glResp.queued -eq $true)

$state = Invoke-RestMethod -Uri "http://127.0.0.1:$mockPort/api/state" -TimeoutSec 10
Test-Check '12. Comments posted & 0 secrets leaked to LLM' ($state.comments_count -ge 2 -and $state.leaked_secrets_seen -eq 0)

Write-Output "=== PWSH SUMMARY: $pass passed, $fail failed ==="
if ($fail -gt 0) { exit 1 }
