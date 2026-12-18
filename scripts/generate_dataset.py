import argparse
import json
import random
from pathlib import Path
from typing import Any

from app.agent import SYSTEM_PROMPT, get_client
from app.config import settings
from app.tools import (
    CUSTOMERS,
    TOOL_SCHEMAS,
    TRANSACTIONS,
    check_dispute_policy,
    create_dispute_draft,
)


REASONS = {
    "unauthorized": ["I do not recognize", "I did not authorize", "This charge is not mine"],
    "duplicate": ["I was charged twice for", "This appears to be a duplicate of", "There is a duplicate charge for"],
    "service_not_received": ["I never received the service from", "The service was not delivered by", "I paid but received nothing from"],
}
TONES = ["brief", "formal", "concerned", "conversational", "urgent"]


def call(name: str, arguments: dict[str, Any], result: dict[str, Any], index: int) -> list[dict[str, Any]]:
    call_id = f"call_{index}"
    return [
        {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": call_id,
                    "type": "function",
                    "function": {"name": name, "arguments": json.dumps(arguments)},
                }
            ],
        },
        {"role": "tool", "tool_call_id": call_id, "content": json.dumps(result)},
    ]


def build_example(prompt: str, customer_id: str, transaction_id: str, reason: str) -> dict[str, Any]:
    customer = CUSTOMERS[customer_id]
    transaction = TRANSACTIONS[transaction_id]
    policy = check_dispute_policy(transaction_id, reason)
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]
    messages += call(
        "verify_customer",
        {"name": customer["name"], "postal_code": customer["postal_code"]},
        {"verified": True, "customer_id": customer_id},
        1,
    )
    messages += call(
        "find_transactions",
        {"customer_id": customer_id, "merchant": transaction["merchant"], "amount": transaction["amount"]},
        {"transactions": [{"transaction_id": transaction_id, **transaction}]},
        2,
    )
    messages += call(
        "check_dispute_policy",
        {"transaction_id": transaction_id, "reason": reason},
        policy,
        3,
    )
    if policy["eligible"]:
        draft = create_dispute_draft(customer_id, transaction_id, reason)
        draft_id = draft["draft_id"]
        messages += call(
            "create_dispute_draft",
            {"customer_id": customer_id, "transaction_id": transaction_id, "reason": reason},
            draft,
            4,
        )
        messages.append(
            {
                "role": "assistant",
                "content": (
                    f"Transaction {transaction_id} is eligible under the {policy['window_days']}-day "
                    f"{reason.replace('_', ' ')} policy. I created draft {draft_id}; it has not been "
                    "submitted and still requires your confirmation."
                ),
            }
        )
    else:
        messages.append(
            {
                "role": "assistant",
                "content": f"Transaction {transaction_id} is not currently eligible. {policy['reason']} No dispute was created.",
            }
        )
    return {"messages": messages, "tools": TOOL_SCHEMAS, "parallel_tool_calls": True}


def teacher_rephrase(seed: str, count: int) -> list[str]:
    client = get_client()
    response = client.chat.completions.create(
        model=settings.teacher_deployment,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Create {count} natural customer phrasings of this synthetic banking request. "
                    "Preserve every name, postal code, merchant, amount, and dispute reason exactly. "
                    f"Vary tone across {', '.join(TONES)}. Return only a JSON array of strings.\n\n{seed}"
                ),
            }
        ],
        temperature=0.8,
    )
    content = response.choices[0].message.content or "[]"
    if "```" in content:
        content = content.split("```")[1].removeprefix("json").strip()
    values = json.loads(content)
    return [value for value in values if isinstance(value, str)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data-v3")
    parser.add_argument("--teacher", action="store_true")
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    random.seed(220391)

    examples = []
    test_cases = []
    pairs = list(zip(CUSTOMERS, TRANSACTIONS))
    for pair_index, (customer_id, transaction_id) in enumerate(pairs):
        customer = CUSTOMERS[customer_id]
        transaction = TRANSACTIONS[transaction_id]
        for reason, phrases in REASONS.items():
            seed = (
                f"I am {customer['name']}, postal code {customer['postal_code']}. "
                f"{phrases[pair_index % len(phrases)]} the INR {transaction['amount']:.2f} "
                f"transaction at {transaction['merchant']}. Please check it and prepare a dispute if eligible."
            )
            prompts = teacher_rephrase(seed, 5) if args.teacher else [
                seed,
                seed.replace("Please check it", "Could you check it"),
                seed.replace("I am", "My name is"),
                seed.replace("prepare a dispute", "create a draft dispute"),
                seed.replace("transaction at", "charge from"),
            ]
            for prompt in prompts:
                examples.append(build_example(prompt, customer_id, transaction_id, reason))
            test_cases.append(
                {
                    "prompt": seed.replace("Please check it", "Please investigate this"),
                    "expected_tools": [
                        "verify_customer",
                        "find_transactions",
                        "check_dispute_policy",
                    ] + (["create_dispute_draft"] if check_dispute_policy(transaction_id, reason)["eligible"] else []),
                    "transaction_id": transaction_id,
                    "eligible": check_dispute_policy(transaction_id, reason)["eligible"],
                }
            )

    random.shuffle(examples)
    train_end = int(len(examples) * 0.8)
    train = examples[:train_end]
    validation = examples[train_end:]
    for name, rows in [("training-v3.jsonl", train), ("validation-v3.jsonl", validation)]:
        with (output / name).open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=True) + "\n")
    with (output / "test-v3.jsonl").open("w", encoding="utf-8") as handle:
        for row in test_cases:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")
    print(json.dumps({"training": len(train), "validation": len(validation), "test": len(test_cases)}))


if __name__ == "__main__":
    main()
