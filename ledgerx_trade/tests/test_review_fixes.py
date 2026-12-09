import json
import os
import sys
from datetime import date

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import spec  # noqa: E402

from ledgerx_trade.engine import lc  # noqa: E402
from ledgerx_trade.utils import shipment as sh  # noqa: E402


def test_every_format_autoname_uses_braces():
	for d in spec.DOCTYPES:
		a = d.get("autoname") or ""
		if a.startswith("format:"):
			assert "{" in a and ".YYYY." not in a and ".#" not in a, d["name"]


def test_booked_cost_row_cannot_be_unbooked_or_repriced():
	old = [{"name": "a", "cost_type": "F", "amount": 100, "currency": "EGP", "exchange_rate": 0, "is_estimate": 0, "booked_voucher": "LCV-1"}]
	assert sh.booked_row_problems(old, old) == []
	for change in ({"booked_voucher": ""}, {"exchange_rate": 50}, {"is_estimate": 1}, {"amount": 90}):
		assert sh.booked_row_problems(old, [{**old[0], **change}]), change
	assert sh.booked_row_problems(old, [])  # deleted
	assert sh.booked_row_problems([], [{"name": "n", "booked_voucher": "LCV-9"}])  # a new row arriving already booked


def test_container_size_selects_tiers():
	tiers = [{"size_group": "20ft", "from_day": 1, "to_day": 5, "rate": 10}, {"size_group": "40ft", "from_day": 1, "to_day": 5, "rate": 20},
	         {"size_group": "Any", "from_day": 6, "to_day": 0, "rate": 30}]
	assert [t["rate"] for t in sh.tiers_for_size(tiers, "40HC")] == [20, 30]
	assert [t["rate"] for t in sh.tiers_for_size(tiers, "20GP")] == [10, 30]
	assert [t["rate"] for t in sh.tiers_for_size(tiers, "Other")] == [30]


def test_tariff_problems_are_reported():
	assert sh.tier_problems([{"from_day": 1, "to_day": 5, "rate": 10}, {"from_day": 6, "to_day": 0, "rate": 20}]) == []
	assert sh.tier_problems([{"from_day": 5, "to_day": 2, "rate": 10}])
	assert sh.tier_problems([{"from_day": 1, "to_day": 5, "rate": -1}])
	assert sh.tier_problems([{"from_day": 1, "to_day": 5, "rate": 1}, {"from_day": 4, "to_day": 9, "rate": 1}])  # overlap


def test_uncovered_days_block_booking_and_are_reported():
	res = sh.container_charge(date(2026, 6, 1), date(2026, 6, 20), 5, [{"size_group": "Any", "from_day": 1, "to_day": 5, "rate": 10}], "40GP")
	assert res["uncovered"] > 0


def test_free_days_unknown_is_not_invented():
	assert sh.resolve_free_days(0, 0, 0) is None
	assert sh.resolve_free_days(None, 4, 9) == 4
	assert sh.resolve_free_days(3, 4, 9) == 3
	assert sh.resolve_free_days(0, 0, 9) == 9


def test_hs_review_needs_a_real_rate_or_an_explicit_duty_free_flag():
	assert not sh.can_review(0, 0, 0)
	assert not sh.can_review(None, None, 0)
	assert sh.can_review(5, 0, 0) and sh.can_review(0, 3, 0) and sh.can_review(0, 0, 1)
	assert not sh.can_review(5, 0, 1)  # duty free yet has a rate: contradictory


def test_estimate_is_not_counted_once_the_real_cost_of_the_same_category_exists():
	rows = [{"amount": 100, "currency": "EGP", "cost_type": "Duty", "is_estimate": 1}, {"amount": 120, "currency": "EGP", "cost_type": "Duty", "is_estimate": 0},
	        {"amount": 50, "currency": "EGP", "cost_type": "Freight", "is_estimate": 1}]
	cats = {"Duty": "Customs Duty", "Freight": "Freight"}
	_, total = sh.cost_rows(rows, "EGP", "EGP", None, cats)
	assert total == 170


def test_finished_statuses_leave_every_other_status_open():
	allst = spec.SHIPMENT_STATUS.split("\n")
	assert set(sh.FINISHED) <= set(allst) and "Cleared" not in sh.FINISHED


def test_lc_with_documents_presented_no_longer_nags():
	x = {"status": "Documents Presented", "expiry_date": date(2026, 5, 1), "latest_shipment_date": date(2026, 4, 1)}
	assert lc.lc_alerts(x, date(2026, 5, 10), 7) == []


def test_reminder_key_survives_html_clean_up():
	assert sh.todo_key("aci", "S-1&x") == "[trd:aci:S-1&x]" or "&" not in sh.todo_key("aci", "S-1&x")
