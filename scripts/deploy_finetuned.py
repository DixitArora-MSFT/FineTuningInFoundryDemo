import argparse
import json
import os
import subprocess
from pathlib import Path

from app.agent import get_client


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--deployment-name", default="bfsi-disputes-ft")
    parser.add_argument("--capacity", type=int, default=20)
    parser.add_argument("--output", default="artifacts/fine_tuned_deployment.json")
    parser.add_argument("--account-name", default=os.getenv("AZURE_AI_ACCOUNT_NAME"))
    parser.add_argument("--resource-group", default=os.getenv("AZURE_RESOURCE_GROUP"))
    parser.add_argument("--subscription", default=os.getenv("AZURE_SUBSCRIPTION_ID"))
    args = parser.parse_args()
    if not args.account_name:
        parser.error("--account-name or AZURE_AI_ACCOUNT_NAME is required")
    if not args.resource_group:
        parser.error("--resource-group or AZURE_RESOURCE_GROUP is required")

    job = get_client().fine_tuning.jobs.retrieve(args.job_id)
    if job.status != "succeeded" or not job.fine_tuned_model:
        raise RuntimeError(f"Fine-tuning job is not deployable: status={job.status}")

    command = [
        "az.cmd" if os.name == "nt" else "az",
        "cognitiveservices", "account", "deployment", "create",
        "--name", args.account_name,
        "--resource-group", args.resource_group,
        "--deployment-name", args.deployment_name,
        "--model-name", job.fine_tuned_model,
        "--model-version", "1",
        "--model-format", "OpenAI",
        "--sku-name", "GlobalStandard",
        "--sku-capacity", str(args.capacity),
        "--output", "json",
    ]
    if args.subscription:
        command.extend(["--subscription", args.subscription])
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    deployment = json.loads(result.stdout)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            {
                "job_id": job.id,
                "fine_tuned_model": job.fine_tuned_model,
                "deployment_name": args.deployment_name,
                "deployment": deployment,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(json.dumps({"deployment_name": args.deployment_name, "model": job.fine_tuned_model}))


if __name__ == "__main__":
    main()
