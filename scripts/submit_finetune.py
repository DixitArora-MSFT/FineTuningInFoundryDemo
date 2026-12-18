import argparse
import json
import os
import time
from pathlib import Path

from app.agent import get_client


def wait_for_file(client, file_id: str) -> None:
    for _ in range(60):
        status = client.files.retrieve(file_id).status
        if status == "processed":
            return
        if status == "error":
            raise RuntimeError(f"File processing failed: {file_id}")
        time.sleep(10)
    raise TimeoutError(f"Timed out waiting for file: {file_id}")


def upload_file(client, path: Path):
    with path.open("rb") as handle:
        return client.files.create(file=handle, purpose="fine-tune")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--training", default="data-v3/training-v3.jsonl")
    parser.add_argument("--validation", default="data-v3/validation-v3.jsonl")
    parser.add_argument("--output", default="artifacts/fine_tune_job.json")
    parser.add_argument(
        "--model",
        default=os.getenv("FINE_TUNING_MODEL", "gpt-4.1-mini-2025-04-14"),
    )
    parser.add_argument("--suffix", default="bfsi-disputes")
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--learning-rate-multiplier", type=float, default=0.5)
    args = parser.parse_args()
    client = get_client()

    training_file = upload_file(client, Path(args.training))
    validation_file = upload_file(client, Path(args.validation))
    wait_for_file(client, training_file.id)
    wait_for_file(client, validation_file.id)

    job = client.fine_tuning.jobs.create(
        model=args.model,
        training_file=training_file.id,
        validation_file=validation_file.id,
        suffix=args.suffix,
        method={"type": "supervised"},
        hyperparameters={
            "n_epochs": args.epochs,
            "learning_rate_multiplier": args.learning_rate_multiplier,
        },
        extra_body={"trainingType": "developerTier"},
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(job.model_dump_json(indent=2), encoding="utf-8")
    print(json.dumps({"job_id": job.id, "status": job.status}))


if __name__ == "__main__":
    main()
