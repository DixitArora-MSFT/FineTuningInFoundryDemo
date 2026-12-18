[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string]$SubscriptionId,

    [string]$EnvironmentName = "bfsi-finetuning-demo",
    [string]$ResourceGroup = "rg-bfsi-finetuning-demo",
    [string]$Location = "centralindia",
    [string]$ModelLocation = "southindia",
    [string]$ProjectName = "bfsi-finetuning-demo",
    [string]$AccountName = "",
    [string]$BaseModelVersion = "2025-04-14",
    [string]$TeacherModelVersion = "2025-04-14"
)

$ErrorActionPreference = "Stop"
$env:AZURE_DEV_USER_AGENT = "microsoft_foundry_skill"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

foreach ($command in @("az", "azd")) {
    if (-not (Get-Command $command -ErrorAction SilentlyContinue)) {
        throw "'$command' is required and was not found on PATH."
    }
}

az account show --subscription $SubscriptionId --output none
if ($LASTEXITCODE -ne 0) {
    throw "Cannot access Azure subscription '$SubscriptionId'. Run 'az login' and try again."
}

$environmentPath = Join-Path $root ".azure\$EnvironmentName"
if (Test-Path -LiteralPath $environmentPath) {
    azd env select $EnvironmentName --no-prompt
    $existingSubscription = azd env get-value AZURE_SUBSCRIPTION_ID `
        --environment $EnvironmentName `
        --cwd $root 2>$null
    $existingResourceGroup = azd env get-value AZURE_RESOURCE_GROUP `
        --environment $EnvironmentName `
        --cwd $root 2>$null
    $existingSubscriptionValue = if ($existingSubscription) {
        $existingSubscription.Trim()
    } else {
        ""
    }
    $existingResourceGroupValue = if ($existingResourceGroup) {
        $existingResourceGroup.Trim()
    } else {
        ""
    }
    if (
        ($existingSubscriptionValue -and $existingSubscriptionValue -ne $SubscriptionId) -or
        ($existingResourceGroupValue -and $existingResourceGroupValue -ne $ResourceGroup)
    ) {
        throw (
            "azd environment '$EnvironmentName' belongs to subscription " +
            "'$existingSubscriptionValue' and resource group " +
            "'$existingResourceGroupValue'. Use a new -EnvironmentName " +
            "instead of reusing deployment state across targets."
        )
    }
} else {
    azd env new $EnvironmentName `
        --subscription $SubscriptionId `
        --location $Location `
        --no-prompt
}
if ($LASTEXITCODE -ne 0) {
    throw "Failed to initialize azd environment '$EnvironmentName'."
}

$deployments = @(
    @{
        name = "gpt-4-1-mini-base"
        model = @{
            name = "gpt-4.1-mini"
            format = "OpenAI"
            version = $BaseModelVersion
        }
        sku = @{
            name = "GlobalStandard"
            capacity = 20
        }
    },
    @{
        name = "gpt-4-1-teacher"
        model = @{
            name = "gpt-4.1"
            format = "OpenAI"
            version = $TeacherModelVersion
        }
        sku = @{
            name = "GlobalStandard"
            capacity = 10
        }
    }
) | ConvertTo-Json -Compress -Depth 10

$values = [ordered]@{
    AZURE_SUBSCRIPTION_ID = $SubscriptionId
    AZURE_RESOURCE_GROUP = $ResourceGroup
    AZURE_LOCATION = $Location
    AZURE_AI_DEPLOYMENTS_LOCATION = $ModelLocation
    AZURE_AI_PROJECT_NAME = $ProjectName
    AI_PROJECT_DEPLOYMENTS = $deployments
    AI_PROJECT_CONNECTION_CREDENTIALS = "{}"
    AI_PROJECT_CONNECTIONS = "[]"
    AI_PROJECT_DEPENDENT_RESOURCES = "[]"
    ENABLE_HOSTED_AGENTS = "false"
    ENABLE_CAPABILITY_HOST = "false"
    ENABLE_MONITORING = "true"
}
if ($AccountName) {
    $values.AZURE_AI_ACCOUNT_NAME = $AccountName
}

foreach ($entry in $values.GetEnumerator()) {
    azd env set $entry.Key $entry.Value
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to set azd value '$($entry.Key)'."
    }
}

azd provision --environment $EnvironmentName --no-prompt
if ($LASTEXITCODE -ne 0) {
    throw "Provisioning failed. Check model availability, quota, RBAC, and the selected regions."
}

Write-Host ""
Write-Host "Provisioning completed for azd environment '$EnvironmentName'."
Write-Host "Load its runtime values with:"
Write-Host "  . .\scripts\load_azd_env.ps1 -EnvironmentName $EnvironmentName"
