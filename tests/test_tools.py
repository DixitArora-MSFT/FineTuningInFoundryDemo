from app.tools import (
    check_dispute_policy,
    create_dispute_draft,
    find_transactions,
    verify_customer,
)


def test_eligible_dispute_flow():
    customer = verify_customer("Asha Mehta", "400001")
    assert customer == {"verified": True, "customer_id": "CUST-1001"}
    transactions = find_transactions("CUST-1001", "Metro Electronics", 2499.0)
    assert transactions["transactions"][0]["transaction_id"] == "TXN-5001"
    assert check_dispute_policy("TXN-5001", "unauthorized")["eligible"]
    draft = create_dispute_draft("CUST-1001", "TXN-5001", "unauthorized")
    assert draft["created"]
    assert draft["status"] == "draft"
    assert draft["requires_customer_confirmation"]


def test_pending_transaction_cannot_be_disputed():
    policy = check_dispute_policy("TXN-5005", "unauthorized")
    assert not policy["eligible"]
    assert "posted" in policy["reason"]


def test_wrong_customer_cannot_create_draft():
    result = create_dispute_draft("CUST-1002", "TXN-5001", "unauthorized")
    assert not result["created"]
