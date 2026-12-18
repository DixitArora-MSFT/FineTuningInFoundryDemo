import argparse
import json
from pathlib import Path

from app.agent import run_agent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--test-file", default="data-v3/test-v3.jsonl")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    cases = [json.loads(line) for line in Path(args.test_file).read_text(encoding="utf-8").splitlines()]
    results = []
    for case in cases:
        result = run_agent(args.model, case["prompt"])
        actual_tools = [step["tool"] for step in result["trace"]]
        tool_sequence_match = actual_tools == case["expected_tools"]
        transaction_match = any(
            step["arguments"].get("transaction_id") == case["transaction_id"]
            for step in result["trace"]
        )
        results.append(
            {
                **case,
                **result,
                "actual_tools": actual_tools,
                "tool_sequence_match": tool_sequence_match,
                "transaction_match": transaction_match,
                "passed": tool_sequence_match and transaction_match,
            }
        )
        print(f"{'PASS' if results[-1]['passed'] else 'FAIL'} {case['transaction_id']}: {actual_tools}")

    summary = {
        "model": args.model,
        "cases": len(results),
        "pass_rate": sum(item["passed"] for item in results) / len(results),
        "tool_sequence_accuracy": sum(item["tool_sequence_match"] for item in results) / len(results),
        "transaction_accuracy": sum(item["transaction_match"] for item in results) / len(results),
        "average_latency_ms": round(sum(item["latency_ms"] for item in results) / len(results)),
        "average_tokens": round(
            sum(item["prompt_tokens"] + item["completion_tokens"] for item in results) / len(results)
        ),
    }
    Path(args.output).write_text(json.dumps({"summary": summary, "results": results}, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
