#Requires -Version 7.0
. (Join-Path $PSScriptRoot 'common.ps1')

$cfg = Get-PrEnv
$db = if ($cfg['PR_DB']) { $cfg['PR_DB'] } else { 'prreview' }
$dbUser = if ($cfg['PR_DB_USER']) { $cfg['PR_DB_USER'] } else { 'pradmin' }

$pairs = [ordered]@{
    mode                  = if ($cfg['PR_MODE']) { $cfg['PR_MODE'] } else { 'mock' }
    mock_hub_url          = 'http://pr-review-mock-hub:8101'
    github_webhook_secret = if ($cfg['GITHUB_WEBHOOK_SECRET']) { $cfg['GITHUB_WEBHOOK_SECRET'] } else { '' }
    gitlab_webhook_token  = if ($cfg['GITLAB_WEBHOOK_TOKEN']) { $cfg['GITLAB_WEBHOOK_TOKEN'] } else { '' }
    ai_provider           = if ($cfg['AI_PROVIDER']) { $cfg['AI_PROVIDER'] } else { 'mock' }
    ai_endpoint_url       = if ($cfg['AI_ENDPOINT_URL']) { $cfg['AI_ENDPOINT_URL'] } else { 'http://pr-review-mock-hub:8101/v1/chat/completions' }
    ai_model              = if ($cfg['AI_MODEL']) { $cfg['AI_MODEL'] } else { 'local-pr-reviewer-v1' }
    ai_api_key            = if ($cfg['AI_API_KEY']) { $cfg['AI_API_KEY'] } else { '' }
    github_token          = if ($cfg['GITHUB_TOKEN']) { $cfg['GITHUB_TOKEN'] } else { '' }
    gitlab_token          = if ($cfg['GITLAB_TOKEN']) { $cfg['GITLAB_TOKEN'] } else { '' }
    gitlab_base_url       = if ($cfg['GITLAB_BASE_URL']) { $cfg['GITLAB_BASE_URL'] } else { 'https://gitlab.com' }
    max_diff_chars        = if ($cfg['MAX_DIFF_CHARS']) { $cfg['MAX_DIFF_CHARS'] } else { '24000' }
    outbox_max_tries      = if ($cfg['OUTBOX_MAX_TRIES']) { $cfg['OUTBOX_MAX_TRIES'] } else { '40' }
}

$sqlLines = [System.Collections.Generic.List[string]]::new()
$sqlLines.Add('BEGIN;')
foreach ($k in $pairs.Keys) {
    $ks = $k.Replace("'", "''")
    $vs = ([string]$pairs[$k]).Replace("'", "''")
    $sqlLines.Add("INSERT INTO pr_review.reviewer_config(key,value,updated_at) VALUES ('$ks','$vs',now()) ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value, updated_at=now();")
}
$sqlLines.Add('COMMIT;')
$sqlText = ($sqlLines -join [Environment]::NewLine)

$dk = Get-DockerCommand
if ($dk.Count -eq 2) {
    $sqlText | & $dk[0] $dk[1] exec -i pr-review-postgres psql -v ON_ERROR_STOP=1 -U $dbUser -d $db | Out-Null
} else {
    $sqlText | & $dk[0] exec -i pr-review-postgres psql -v ON_ERROR_STOP=1 -U $dbUser -d $db | Out-Null
}
Write-Output 'Synced runtime config into pr_review.reviewer_config.'
