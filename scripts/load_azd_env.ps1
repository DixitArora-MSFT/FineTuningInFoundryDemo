[CmdletBinding()]
param(
    [string]$EnvironmentName = ""
)

$ErrorActionPreference = "Stop"
$env:AZURE_DEV_USER_AGENT = "microsoft_foundry_skill"
$root = Split-Path -Parent $PSScriptRoot
$environmentArgs = if ($EnvironmentName) { @("--environment", $EnvironmentName) } else { @() }

function Get-AzdValue {
    param([Parameter(Mandatory)][string]$Name)

    $value = azd env get-value $Name @environmentArgs --cwd $root
    if ($LASTEXITCODE -ne 0 -or -not $value) {
        throw "Unable to read '$Name' from the selected azd environment."
    }
    return $value.Trim()
}

$env:AZURE_AI_PROJECT_ENDPOINT = Get-AzdValue "AZURE_AI_PROJECT_ENDPOINT"
$env:AZURE_AI_ACCOUNT_NAME = Get-AzdValue "AZURE_AI_ACCOUNT_NAME"
$env:AZURE_RESOURCE_GROUP = Get-AzdValue "AZURE_RESOURCE_GROUP"
$env:AZURE_SUBSCRIPTION_ID = Get-AzdValue "AZURE_SUBSCRIPTION_ID"
$env:BASE_MODEL_DEPLOYMENT = "gpt-4-1-mini-base"
$env:TEACHER_MODEL_DEPLOYMENT = "gpt-4-1-teacher"
$env:FINE_TUNED_MODEL_DEPLOYMENT = "bfsi-disputes-ft"
$env:FINE_TUNING_MODEL = "gpt-4.1-mini-2025-04-14"

Write-Host "Loaded Foundry runtime configuration for $env:AZURE_AI_PROJECT_ENDPOINT"
