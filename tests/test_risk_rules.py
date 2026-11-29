import pytest

from risk_rules import label_risk, score_transaction


def make_tx(**overrides):
    """A clearly low-risk transaction; tests change one field at a time."""
    tx = {
        "device_risk_score": 10,
        "is_international": 0,
        "amount_usd": 40,
        "velocity_24h": 1,
        "failed_logins_24h": 0,
        "prior_chargebacks": 0,
        "kyc_level": "full",
        "account_age_days": 700,
    }
    tx.update(overrides)
    return tx


def test_label_risk_thresholds():
    assert label_risk(10) == "low"
    assert label_risk(35) == "medium"
    assert label_risk(75) == "high"


@pytest.mark.parametrize("score,label", [(0, "low"), (29, "low"), (30, "medium"), (59, "medium"), (60, "high"), (100, "high")])
def test_label_boundaries(score, label):
    assert label_risk(score) == label


def test_large_amount_adds_risk():
    assert score_transaction(make_tx(amount_usd=1200)) >= 25


@pytest.mark.parametrize(
    "change",
    [
        {"device_risk_score": 45},
        {"device_risk_score": 85},
        {"is_international": 1},
        {"amount_usd": 600},
        {"amount_usd": 1500},
        {"velocity_24h": 4},
        {"velocity_24h": 8},
        {"failed_logins_24h": 2},
        {"failed_logins_24h": 6},
        {"prior_chargebacks": 1},
        {"prior_chargebacks": 3},
        {"kyc_level": "basic"},
        {"account_age_days": 60},
        {"account_age_days": 10},
    ],
)
def test_each_risk_signal_raises_score(change):
    assert score_transaction(make_tx(**change)) > score_transaction(make_tx())


def test_stronger_signal_raises_score_more():
    assert score_transaction(make_tx(device_risk_score=85)) > score_transaction(make_tx(device_risk_score=45))
    assert score_transaction(make_tx(velocity_24h=8)) > score_transaction(make_tx(velocity_24h=4))
    assert score_transaction(make_tx(prior_chargebacks=3)) > score_transaction(make_tx(prior_chargebacks=1))


def test_score_stays_between_0_and_100():
    worst = make_tx(
        device_risk_score=100, is_international=1, amount_usd=9000, velocity_24h=20,
        failed_logins_24h=20, prior_chargebacks=5, kyc_level="basic", account_age_days=1,
    )
    assert score_transaction(worst) == 100
    assert score_transaction(make_tx()) == 0


def test_clearly_low_risk_transaction_is_low():
    assert label_risk(score_transaction(make_tx())) == "low"


def test_clearly_fraudulent_pattern_is_high():
    tx = make_tx(
        device_risk_score=85, is_international=1, amount_usd=1400, velocity_24h=8,
        failed_logins_24h=7, kyc_level="basic", account_age_days=18,
    )
    assert label_risk(score_transaction(tx)) == "high"


def test_missing_optional_fields_are_handled():
    assert score_transaction({}) == 0
    tx = make_tx(kyc_level=float("nan"), account_age_days=float("nan"), prior_chargebacks=None)
    assert score_transaction(tx) == 0
    # A missing field must not hide the other risk signals.
    assert score_transaction({"amount_usd": 1500, "is_international": 1}) == 40
