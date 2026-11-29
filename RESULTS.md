# Fraud Scoring: Before and After

## What was wrong
The scoring rules treated four classic fraud signals as *safe*: a risky device, an international purchase, a burst of
transactions in 24 hours, and an account with past chargebacks. Each one **lowered** the risk score. As a result, the
riskiest transactions scored lowest. The code also ignored how new an account is and how well it was verified.

## Results (20 sample transactions, 8 known chargebacks)

| Measure | Before | After |
|---|---|---|
| Chargebacks labeled **high** | 0 of 8 | **8 of 8** |
| Chargebacks labeled medium | 0 of 8 | 0 of 8 |
| Chargebacks labeled low (missed) | 8 of 8 | **0 of 8** |
| Fraud loss dollars flagged as high risk | $0.00 | **$4,854.98** (100% of loss) |
| Fraud loss dollars sitting in "low" | $4,854.98 | $0.00 |
| False positives (normal transactions labeled high) | 0 | **0** |
| Normal transactions labeled medium (review queue) | 2 | 4 |

Before the fix, the fraud team would have seen none of this loss. After it, every chargeback is in the high-risk list,
and none of the 12 normal transactions is labeled high.

## What changed, in plain terms
- Risky device, international, high velocity and prior chargebacks now **add** risk.
- New small signals: a "basic" identity check (+5) and a very new account (+10 under 30 days, +5 under 90 days).
- Missing information no longer crashes scoring or hides other risk signals.
- The summary now reads High, then Medium, then Low, and shows **fraud loss dollars** for each label.
- `pytest` now works from the repo root.

## Things to know
- **Medium queue:** 4 normal transactions are medium. Two are large purchases ($2,200 and $2,400) from a long-standing
  UK account, and two are mid-sized purchases that have only one or two mild signals. Analysts can review these cheaply.
- **Small sample:** This is only 20 transactions. The thresholds are simple, round numbers that can be explained to a
  business reader, but they have not been tested on a larger or held-out data set.
- **Close call:** Transaction 50008 scores exactly 60, the lowest score that counts as high. A slightly less risky
  version would fall into medium, so thresholds should be re-checked on real volumes before go-live.
