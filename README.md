# BFSI Fine-Tuning Demo

A synthetic transaction-dispute assistant demonstrating distillation and
supervised fine-tuning (SFT) in Microsoft Foundry. The data is fictional, and
the final tool only creates a draft; it never submits a financial dispute.

## Demo flow

1. Compare the base and fine-tuned models on the same customer request.
2. Inspect the deterministic tool trace: customer verification, transaction
   lookup, policy check, and draft creation.
3. Compare task accuracy, latency, and token usage on a held-out test set.
4. Show the training data, fine-tuning job, model deployment, and evaluation in
   Microsoft Foundry.

## Prerequisites

- PowerShell 7, Python 3.11+, Azure CLI, and Azure Developer CLI (`azd`)
- Permission to create resource groups, Foundry resources, projects, role
  assignments, and model deployments
- Fine-tuning access and sufficient `GlobalStandard` quota for `gpt-4.1` and
  `gpt-4.1-mini` in the selected model region

Model availability and fine-tuning quota are subscription- and region-specific.
The defaults reproduce the original deployment (`centralindia` resource group,
`southindia` models), but both locations can be overridden.

## Recreate in another subscription

Clone the repository, authenticate, install the application, and provision a
fresh Foundry account and project:

```powershell
git clone https://github.com/DixitArora-MSFT/FineTuningInFoundryDemo.git
cd FineTuningInFoundryDemo

az login
python -m pip install -e ".[dev]"

.\scripts\bootstrap.ps1 `
  -SubscriptionId "<subscription-id>" `
  -EnvironmentName "bfsi-finetuning-demo" `
  -ResourceGroup "rg-bfsi-finetuning-demo"

. .\scripts\load_azd_env.ps1 -EnvironmentName "bfsi-finetuning-demo"
pytest -q
```

Use `-Location`, `-ModelLocation`, `-ProjectName`, or `-AccountName` when the
defaults are unavailable or conflict with an existing globally unique account
name. The bootstrap script provisions:

- A Foundry account and project
- Application Insights monitoring
- `gpt-4-1-mini-base` at 20K TPM
- `gpt-4-1-teacher` at 10K TPM
- Project-scoped access for the provisioning identity

The `.azure` directory is intentionally excluded from Git. Run the bootstrap
script for each subscription or environment instead of copying that state.

## Rebuild the fine-tuned model

The repository contains the synthetic training, validation, and held-out test
sets, so teacher-based data regeneration is optional.

First establish the base-model result:

```powershell
python scripts\evaluate.py `
  --model $env:BASE_MODEL_DEPLOYMENT `
  --output artifacts\baseline_results_v3.json
```

Submit and monitor a new SFT job:

```powershell
python scripts\submit_finetune.py --output artifacts\fine_tune_job.json

$job = Get-Content artifacts\fine_tune_job.json | ConvertFrom-Json
python scripts\monitor_finetune.py `
  --job-id $job.id `
  --output artifacts\fine_tune_status.json
```

Fine-tuning is asynchronous and billable. When it succeeds, deploy the model
returned by that job:

```powershell
python scripts\deploy_finetuned.py `
  --job-id $job.id `
  --deployment-name $env:FINE_TUNED_MODEL_DEPLOYMENT
```

Allow several minutes for data-plane readiness, then evaluate it:

```powershell
python scripts\evaluate.py `
  --model $env:FINE_TUNED_MODEL_DEPLOYMENT `
  --output artifacts\fine_tuned_results.json
```

Do not reuse job IDs or fine-tuned model IDs from another Foundry resource.
Training files, jobs, and customized model IDs belong to the resource where
they were created.

## Run the demo

In every new PowerShell session, load the selected azd environment before
starting the application:

```powershell
. .\scripts\load_azd_env.ps1 -EnvironmentName "bfsi-finetuning-demo"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

## Optional dataset regeneration

The teacher deployment can generate new synthetic phrasings:

```powershell
python scripts\generate_dataset.py --teacher --output data-generated
```

Review and validate regenerated data before using it for training. Never use
the held-out test set for training or model selection.

## Remove an environment

Only delete Azure resources after the replacement environment has completed
provisioning, fine-tuning, deployment, and evaluation. Deleting a resource
group permanently removes its files, jobs, customized models, deployments, and
telemetry:

```powershell
az group delete `
  --subscription "<subscription-id>" `
  --name "<resource-group>" `
  --yes
```
