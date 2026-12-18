import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

from openai import NotFoundError

from app.agent import get_client


TERMINAL = {"succeeded", "failed", "cancelled"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--interval", type=int, default=60)
    parser.add_argument("--output", default="artifacts/fine_tune_status.json")
    args = parser.parse_args()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    while True:
        try:
            job = get_client().fine_tuning.jobs.retrieve(args.job_id)
        except NotFoundError as exc:
            if "Project not found" not in str(exc):
                raise
            print("Transient project lookup failure; retrying.", flush=True)
            time.sleep(args.interval)
            continue
        snapshot = {
            "checked_at": datetime.now(UTC).isoformat(),
            "job_id": job.id,
            "status": job.status,
            "fine_tuned_model": job.fine_tuned_model,
            "trained_tokens": job.trained_tokens,
            "error": job.error.model_dump() if job.error else None,
        }
        output.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        print(json.dumps(snapshot), flush=True)
        if job.status in TERMINAL:
            raise SystemExit(0 if job.status == "succeeded" else 1)
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
