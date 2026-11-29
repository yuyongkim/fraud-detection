import pandas as pd

from analyze_fraud import load_inputs, score_transactions, summarize_results


def test_known_chargebacks_are_mostly_high_and_normal_transactions_are_not():
    accounts, transactions, chargebacks = load_inputs()
    scored = score_transactions(transactions, accounts)
    is_chargeback = scored["transaction_id"].isin(chargebacks["transaction_id"])

    caught = (scored.loc[is_chargeback, "risk_label"] == "high").mean()
    assert caught >= 0.75
    # No normal transaction is labeled high (no false positives).
    assert not (scored.loc[~is_chargeback, "risk_label"] == "high").any()


def test_summary_is_ordered_and_reports_loss_dollars():
    accounts, transactions, chargebacks = load_inputs()
    summary = summarize_results(score_transactions(transactions, accounts), chargebacks)

    assert list(summary["risk_label"]) == ["high", "medium", "low"]
    assert summary["fraud_loss_usd"].sum() == chargebacks["loss_amount_usd"].sum()
    assert summary["chargebacks"].sum() == len(chargebacks)
    high = summary.set_index("risk_label").loc["high"]
    assert high["fraud_loss_usd"] > 0.75 * chargebacks["loss_amount_usd"].sum()


def test_summary_keeps_empty_labels_and_ignores_duplicate_chargebacks():
    scored = pd.DataFrame(
        {"transaction_id": [1, 2], "amount_usd": [10.0, 20.0], "risk_label": ["low", "low"]}
    )
    chargebacks = pd.DataFrame(
        {"transaction_id": [1, 1], "loss_amount_usd": [5.0, 5.0]}
    )
    summary = summarize_results(scored, chargebacks).set_index("risk_label")

    assert list(summary.index) == ["high", "medium", "low"]
    assert summary.loc["high", "transactions"] == 0
    assert summary.loc["low", "transactions"] == 2
    assert summary.loc["low", "chargebacks"] == 1
