import json
from pathlib import Path


def test_dataset_splits_are_valid_and_disjoint():
    paths = [Path("data-v3/training-v3.jsonl"), Path("data-v3/validation-v3.jsonl")]
    prompt_sets = []
    for path in paths:
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        assert rows
        assert all(row["messages"][0]["role"] == "system" for row in rows)
        assert all(row["messages"][-1]["role"] == "assistant" for row in rows)
        assert all(row["tools"] for row in rows)
        prompt_sets.append({row["messages"][1]["content"] for row in rows})
    assert prompt_sets[0].isdisjoint(prompt_sets[1])
