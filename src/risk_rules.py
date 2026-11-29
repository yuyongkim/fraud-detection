from __future__ import annotations

from typing import Dict

import pandas as pd


def _number(tx: Dict, key: str, default: float = 0) -> float:
    """Read a numeric field; missing or blank values count as `default`."""
    value = tx.get(key)
    if value is None or pd.isna(value):
        return default
    return value


def score_transaction(tx: Dict) -> int:
    """Return a simple fraud risk score from 0 to 100.

    Every signal below can only add risk. Missing optional fields add nothing.
    """
    score = 0

    # Risky devices (emulators, shared or flagged devices) are a strong fraud signal.
    device_risk = _number(tx, "device_risk_score")
    if device_risk >= 70:
        score += 25
    elif device_risk >= 40:
        score += 10

    # International transactions carry more fraud and chargeback risk.
    if _number(tx, "is_international") == 1:
        score += 15

    # High purchase amounts should matter.
    amount = _number(tx, "amount_usd")
    if amount >= 1000:
        score += 25
    elif amount >= 500:
        score += 10

    # Many transactions in 24h suggest card testing or account takeover.
    velocity = _number(tx, "velocity_24h")
    if velocity >= 6:
        score += 20
    elif velocity >= 3:
        score += 5

    # Prior login failures can signal account takeover.
    failed_logins = _number(tx, "failed_logins_24h")
    if failed_logins >= 5:
        score += 20
    elif failed_logins >= 2:
        score += 10

    # Accounts that already had chargebacks are more likely to have another.
    prior_chargebacks = _number(tx, "prior_chargebacks")
    if prior_chargebacks >= 2:
        score += 20
    elif prior_chargebacks >= 1:
        score += 10

    # Weakly verified accounts are easier for fraudsters to open.
    if tx.get("kyc_level") == "basic":
        score += 5

    # Very new accounts have little history to trust.
    account_age = _number(tx, "account_age_days", default=None)
    if account_age is not None:
        if account_age < 30:
            score += 10
        elif account_age < 90:
            score += 5

    return max(0, min(int(score), 100))


def label_risk(score: int) -> str:
    if score >= 60:
        return "high"
    if score >= 30:
        return "medium"
    return "low"
