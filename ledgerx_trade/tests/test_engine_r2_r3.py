from datetime import date

import pytest

from ledgerx_trade.engine import demurrage, duty, lc


# ---- letter of credit ----
def test_balance_with_tolerance():
	b = lc.balance(100000, 10, 95000)
	assert b == {"max_allowed": 110000.0, "available": 15000.0, "over": False}


def test_over_utilised_is_flagged():
	b = lc.balance(100000, 0, 100500)
	assert b["over"] is True and b["available"] == -500.0


def test_presentation_deadline_is_capped_by_expiry():
	assert lc.presentation_deadline(date(2026, 5, 1), 21, date(2026, 6, 30)) == date(2026, 5, 22)
	assert lc.presentation_deadline(date(2026, 6, 20), 21, date(2026, 6, 30)) == date(2026, 6, 30)
	assert lc.presentation_deadline(None, 21, date(2026, 6, 30)) is None
	assert lc.presentation_deadline(date(2026, 5, 1), None, date(2026, 6, 30)) == date(2026, 6, 30)
	assert lc.presentation_deadline(date(2026, 5, 1), 21, None) == date(2026, 5, 22)


def test_problems_found_in_the_terms():
	base = {"amount": 1000, "issue_date": date(2026, 1, 1), "expiry_date": date(2026, 6, 1),
	        "latest_shipment_date": date(2026, 5, 1), "tolerance_pct": 0, "utilised": 0}
	assert lc.lc_problems(base) == []
	assert "latest_shipment_after_expiry" in lc.lc_problems({**base, "latest_shipment_date": date(2026, 7, 1)})
	assert "expiry_before_issue" in lc.lc_problems({**base, "expiry_date": date(2025, 12, 1)})
	assert "over_utilised" in lc.lc_problems({**base, "utilised": 2000})
	assert "amount_missing" in lc.lc_problems({**base, "amount": 0})


def test_alerts_only_for_open_letters():
	today = date(2026, 5, 20)
	lcx = {"status": "Issued", "expiry_date": date(2026, 5, 25), "latest_shipment_date": date(2026, 5, 10)}
	a = lc.lc_alerts(lcx, today, 7)
	assert "expires_soon" in a and "latest_shipment_passed" in a
	assert lc.lc_alerts({**lcx, "status": "Paid"}, today, 7) == []
	assert lc.lc_alerts({**lcx, "status": "Cancelled"}, today, 7) == []
	assert "expired" in lc.lc_alerts({**lcx, "expiry_date": date(2026, 5, 1)}, today, 7)
	assert lc.lc_alerts({"status": "Issued"}, today, 7) == []


# ---- duty ----
def test_duty_estimate():
	assert duty.estimate(10000, 5, 2) == {"duty": 500.0, "other": 200.0, "total": 700.0}


def test_duty_missing_or_negative_rate_is_refused():
	with pytest.raises(ValueError):
		duty.estimate(10000, None)
	with pytest.raises(ValueError):
		duty.estimate(10000, -1)
	assert duty.estimate(0, 5)["total"] == 0.0


# ---- demurrage ----
TIERS = [{"from_day": 1, "to_day": 5, "rate": 10}, {"from_day": 6, "to_day": 10, "rate": 20}, {"from_day": 11, "to_day": 0, "rate": 40}]


def test_free_days_end():
	assert demurrage.free_days_end(date(2026, 3, 1), 5) == date(2026, 3, 6)
	assert demurrage.free_days_end(None, 5) is None


def test_no_charge_inside_free_days():
	r = demurrage.demurrage(date(2026, 3, 1), date(2026, 3, 5), 5, TIERS)
	assert r["days"] == 0 and r["amount"] == 0.0


def test_open_ended_last_tier():
	# discharged 1 Mar, collected 22 Mar: 21 days, 5 free -> 16 chargeable = 5*10 + 5*20 + 6*40
	r = demurrage.demurrage(date(2026, 3, 1), date(2026, 3, 22), 5, TIERS)
	assert r["days"] == 16 and r["amount"] == 5 * 10 + 5 * 20 + 6 * 40
	assert [b["days"] for b in r["breakdown"]] == [5, 5, 6]


def test_gate_out_before_discharge_is_zero_not_negative():
	assert demurrage.demurrage(date(2026, 3, 10), date(2026, 3, 1), 5, TIERS)["days"] == 0


def test_tariff_gap_is_reported_not_guessed():
	gap = [{"from_day": 1, "to_day": 3, "rate": 10}, {"from_day": 6, "to_day": 0, "rate": 20}]
	r = demurrage.demurrage(date(2026, 3, 1), date(2026, 3, 12), 0, gap)
	assert r["uncovered"] == 2  # days 4 and 5 have no rate


def test_no_tariff_means_all_days_uncovered():
	r = demurrage.demurrage(date(2026, 3, 1), date(2026, 3, 12), 2, [])
	assert r["amount"] == 0.0 and r["uncovered"] == r["days"] == 9


def test_missing_dates_mean_nothing_to_charge():
	assert demurrage.demurrage(None, date(2026, 3, 1), 5, TIERS)["days"] == 0


def test_overlapping_tiers_never_charge_a_day_twice():
	over = [{"from_day": 1, "to_day": 5, "rate": 10}, {"from_day": 3, "to_day": 0, "rate": 99}]
	r = demurrage.demurrage(date(2026, 3, 1), date(2026, 3, 9), 0, over)  # 8 days
	assert r["amount"] == 5 * 10 + 3 * 99 and r["uncovered"] == 0 and sum(b["days"] for b in r["breakdown"]) == 8
