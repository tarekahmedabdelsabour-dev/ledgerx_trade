from datetime import datetime, timedelta

import pytest

from ledgerx_trade.engine import aci, costs, documents, uploads


# ---- costs ----
def test_same_currency_needs_no_rate():
	assert costs.to_company(100, None, same_currency=True) == 100.0


def test_foreign_amount_is_converted():
	assert costs.to_company(100, 48.5, same_currency=False) == 4850.0


@pytest.mark.parametrize("rate", [None, 0, -1, ""])
def test_foreign_amount_without_a_rate_is_refused_not_zeroed(rate):
	with pytest.raises(ValueError):
		costs.to_company(100, rate, same_currency=False)


def test_profit_and_margin():
	r = costs.profit(revenue=1000, goods=600, costs=150)
	assert r == {"revenue": 1000.0, "goods": 600.0, "costs": 150.0, "profit": 250.0, "margin_pct": 25.0}


def test_margin_is_none_without_revenue_and_loss_is_negative():
	r = costs.profit(0, 100, 20)
	assert r["profit"] == -120.0 and r["margin_pct"] is None


def test_exchange_difference_can_be_a_negative_cost():
	assert costs.profit(1000, 600, -50)["profit"] == 450.0


def test_rounding_is_to_two_places():
	assert costs.profit(100, 33.333, 33.333)["profit"] == 33.33


# ---- aci ----
def test_deadline_is_departure_minus_hours():
	etd = datetime(2026, 3, 10, 12, 0)
	assert aci.aci_deadline(etd, 8) == datetime(2026, 3, 10, 4, 0)


def test_no_departure_or_no_hours_means_no_deadline():
	assert aci.aci_deadline(None, 8) is None
	assert aci.aci_deadline(datetime(2026, 3, 10), None) is None
	assert aci.aci_deadline(datetime(2026, 3, 10), 0) == datetime(2026, 3, 10)


def test_state_machine():
	now = datetime(2026, 3, 9, 12, 0)
	dl = datetime(2026, 3, 10, 4, 0)  # 16h away
	assert aci.aci_state("Submitted", dl, now) == "ok"
	assert aci.aci_state("Accepted", dl, now) == "ok"
	assert aci.aci_state("Not required", dl, now) == "not_applicable"
	assert aci.aci_state("Not started", dl, now, warn_hours=24) == "due_soon"
	assert aci.aci_state("Not started", dl, now, warn_hours=10) == "ok_for_now"
	assert aci.aci_state("Not started", dl + timedelta(days=-2), now) == "overdue"
	assert aci.aci_state("Rejected", dl, now) == "due_soon"
	assert aci.aci_state("Not started", None, now) == "ok_for_now"


# ---- documents ----
def test_merge_template_adds_only_missing_types_in_order():
	tpl = [{"document_type": "B/L", "required": 1}, {"document_type": "Invoice", "required": 1}, {"document_type": "COO", "required": 0}]
	out = documents.merge_template(["Invoice"], tpl)
	assert [r["document_type"] for r in out] == ["B/L", "COO"]
	assert all(r["status"] == "Missing" for r in out)
	assert out[0]["required"] == 1 and out[1]["required"] == 0


def test_merge_template_twice_adds_nothing():
	tpl = [{"document_type": "B/L", "required": 1}]
	assert documents.merge_template(["B/L"], tpl) == []


def test_missing_required_lists_only_required_missing_rows():
	rows = [
		{"document_type": "B/L", "required": 1, "status": "Missing"},
		{"document_type": "Invoice", "required": 1, "status": "Verified"},
		{"document_type": "COO", "required": 0, "status": "Missing"},
		{"document_type": "Pack", "required": 1, "status": "Not applicable"},
		{"document_type": "Cert", "required": 1, "status": "Received"},
	]
	assert documents.missing_required(rows) == ["B/L"]


def test_received_counts_as_present_but_not_verified():
	assert documents.unverified([{"document_type": "Cert", "required": 1, "status": "Received"}]) == ["Cert"]


# ---- uploads ----
def test_clean_urls_dedupes_and_strips():
	assert uploads.clean_urls(["/private/files/a.pdf", " /private/files/a.pdf", "", None]) == ["/private/files/a.pdf"]


def test_only_own_private_unattached_files_are_takeable():
	ok = {"owner": "me", "attached_to_doctype": None, "is_private": 1}
	assert uploads.file_is_takeable(ok, "me")
	assert not uploads.file_is_takeable({**ok, "owner": "x"}, "me")
	assert not uploads.file_is_takeable({**ok, "attached_to_doctype": "Item"}, "me")
	assert not uploads.file_is_takeable({**ok, "is_private": 0}, "me")
	assert uploads.MAX_BATCH >= 200
