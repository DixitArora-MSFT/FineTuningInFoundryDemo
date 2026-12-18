import hashlib
from typing import Any


CUSTOMERS = {
    "CUST-1001": {"name": "Asha Mehta", "postal_code": "400001", "accounts": ["ACC-91001"]},
    "CUST-1002": {"name": "Rahul Iyer", "postal_code": "560001", "accounts": ["ACC-91002"]},
    "CUST-1003": {"name": "Neha Kapoor", "postal_code": "110001", "accounts": ["ACC-91003"]},
    "CUST-1004": {"name": "Vikram Shah", "postal_code": "380001", "accounts": ["ACC-91004"]},
    "CUST-1005": {"name": "Meera Nair", "postal_code": "682001", "accounts": ["ACC-91005"]},
    "CUST-1006": {"name": "Arjun Rao", "postal_code": "500001", "accounts": ["ACC-91006"]},
}

TRANSACTIONS = {
    "TXN-5001": {"customer_id": "CUST-1001", "account_id": "ACC-91001", "merchant": "Metro Electronics", "amount": 2499.0, "days_ago": 8, "status": "posted"},
    "TXN-5002": {"customer_id": "CUST-1002", "account_id": "ACC-91002", "merchant": "Cloud Bazaar", "amount": 7999.0, "days_ago": 15, "status": "posted"},
    "TXN-5003": {"customer_id": "CUST-1003", "account_id": "ACC-91003", "merchant": "Urban Travel", "amount": 12500.0, "days_ago": 72, "status": "posted"},
    "TXN-5004": {"customer_id": "CUST-1004", "account_id": "ACC-91004", "merchant": "Fresh Basket", "amount": 1840.0, "days_ago": 4, "status": "posted"},
    "TXN-5005": {"customer_id": "CUST-1005", "account_id": "ACC-91005", "merchant": "Quick Fuel", "amount": 3200.0, "days_ago": 2, "status": "pending"},
    "TXN-5006": {"customer_id": "CUST-1006", "account_id": "ACC-91006", "merchant": "Digital World", "amount": 4599.0, "days_ago": 31, "status": "posted"},
}

DISPUTE_WINDOWS = {
    "unauthorized": 60,
    "duplicate": 90,
    "service_not_received": 60,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "verify_customer",
            "description": "Verify a customer using their full name and postal code.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "postal_code": {"type": "string"},
                },
                "required": ["name", "postal_code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_transactions",
            "description": "Find transactions for a verified customer, optionally filtered by merchant or amount.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string"},
                    "merchant": {"type": "string"},
                    "amount": {"type": "number"},
                },
                "required": ["customer_id", "merchant", "amount"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_dispute_policy",
            "description": "Check whether a transaction is eligible for the supplied dispute reason.",
            "parameters": {
                "type": "object",
                "properties": {
                    "transaction_id": {"type": "string"},
                    "reason": {
                        "type": "string",
                        "enum": ["unauthorized", "duplicate", "service_not_received"],
                    },
                },
                "required": ["transaction_id", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_dispute_draft",
            "description": "Create a draft dispute after customer, transaction, and policy checks succeed. This never submits the dispute.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string"},
                    "transaction_id": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["customer_id", "transaction_id", "reason"],
            },
        },
    },
]


def verify_customer(name: str, postal_code: str) -> dict[str, Any]:
    for customer_id, customer in CUSTOMERS.items():
        if customer["name"].casefold() == name.casefold() and customer["postal_code"] == postal_code:
            return {"verified": True, "customer_id": customer_id}
    return {"verified": False, "error": "Customer details did not match."}


def find_transactions(
    customer_id: str, merchant: str | None = None, amount: float | None = None
) -> dict[str, Any]:
    matches = []
    for transaction_id, transaction in TRANSACTIONS.items():
        if transaction["customer_id"] != customer_id:
            continue
        if merchant and merchant.casefold() not in transaction["merchant"].casefold():
            continue
        if amount is not None and abs(transaction["amount"] - amount) > 0.01:
            continue
        matches.append({"transaction_id": transaction_id, **transaction})
    return {"transactions": matches}


def check_dispute_policy(transaction_id: str, reason: str) -> dict[str, Any]:
    transaction = TRANSACTIONS.get(transaction_id)
    if not transaction:
        return {"eligible": False, "error": "Transaction not found."}
    if transaction["status"] != "posted":
        return {
            "eligible": False,
            "reason": "Only posted transactions can be disputed. Wait until the transaction posts.",
        }
    window = DISPUTE_WINDOWS.get(reason)
    if window is None:
        return {"eligible": False, "reason": "Unsupported dispute reason."}
    eligible = transaction["days_ago"] <= window
    return {
        "eligible": eligible,
        "window_days": window,
        "transaction_age_days": transaction["days_ago"],
        "reason": (
            f"The transaction is within the {window}-day dispute window."
            if eligible
            else f"The transaction is outside the {window}-day dispute window."
        ),
    }


def create_dispute_draft(customer_id: str, transaction_id: str, reason: str) -> dict[str, Any]:
    transaction = TRANSACTIONS.get(transaction_id)
    if not transaction or transaction["customer_id"] != customer_id:
        return {"created": False, "error": "Transaction does not belong to the verified customer."}
    policy = check_dispute_policy(transaction_id, reason)
    if not policy.get("eligible"):
        return {"created": False, "error": policy.get("reason", "Transaction is not eligible.")}
    digest = hashlib.sha256(f"{customer_id}:{transaction_id}:{reason}".encode()).hexdigest()[:8].upper()
    return {
        "created": True,
        "draft_id": f"DRAFT-{digest}",
        "status": "draft",
        "requires_customer_confirmation": True,
    }


TOOL_FUNCTIONS = {
    "verify_customer": verify_customer,
    "find_transactions": find_transactions,
    "check_dispute_policy": check_dispute_policy,
    "create_dispute_draft": create_dispute_draft,
}
