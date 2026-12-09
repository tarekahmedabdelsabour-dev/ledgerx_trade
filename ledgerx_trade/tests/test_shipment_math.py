import pytest

from ledgerx_trade.utils.shipment import cost_rows, item_rows, lc_figures


def test_company_currency_cost_needs_no_rate():
	rows, total = cost_rows([{"amount": 100, "currency": "EGP"}], "EGP", "USD", None)
	assert rows[0]["amount_company"] == 100 and total == 100


def test_foreign_cost_uses_its_own_rate():
	rows, total = cost_rows([{"amount": 10, "currency": "USD", "exchange_rate": 50}], "EGP", "USD", 48)
	assert rows[0]["amount_company"] == 500 and total == 500


def test_foreign_cost_falls_back_to_shipment_rate_only_in_shipment_currency():
	rows, _ = cost_rows([{"amount": 10, "currency": "USD"}], "EGP", "USD", 48)
	assert rows[0]["amount_company"] == 480
	with pytest.raises(ValueError, match="1"):
		cost_rows([{"amount": 10, "currency": "EUR"}], "EGP", "USD", 48)


def test_missing_rate_is_an_error_naming_the_row_never_zero():
	with pytest.raises(ValueError, match="2"):
		cost_rows([{"amount": 5, "currency": "EGP"}, {"amount": 10, "currency": "USD"}], "EGP", "USD", None)


def test_negative_cost_is_kept():
	_, total = cost_rows([{"amount": 100, "currency": "EGP"}, {"amount": -20, "currency": "EGP"}], "EGP", "EGP", None)
	assert total == 80


def test_item_duty_uses_the_hs_code_rates():
	hs = {"8703": {"customs_duty_pct": 10, "other_taxes_pct": 5, "review_status": "Reviewed"}}
	rows, total = item_rows([{"item_code": "A", "hs_code": "8703", "value": 1000}], hs, "EGP", "USD", 50)
	assert rows[0]["duty_estimate"] == 7500 and rows[0]["unreviewed"] == 0 and total == 7500


def test_item_without_reviewed_rate_is_flagged_not_counted_as_zero_duty():
	hs = {"8703": {"customs_duty_pct": 10, "other_taxes_pct": 0, "review_status": "Not reviewed"}}
	rows, total = item_rows([{"item_code": "A", "hs_code": "8703", "value": 1000}, {"item_code": "B", "value": 10}], hs, "EGP", "USD", 50)
	assert [r["unreviewed"] for r in rows] == [1, 1]
	assert [r["duty_estimate"] for r in rows] == [0, 0] and total == 0


def test_item_in_foreign_currency_without_rate_is_an_error():
	hs = {"8703": {"customs_duty_pct": 10, "other_taxes_pct": 0, "review_status": "Reviewed"}}
	with pytest.raises(ValueError):
		item_rows([{"item_code": "A", "hs_code": "8703", "value": 1000}], hs, "EGP", "USD", None)


def test_lc_figures_sum_shipments_and_apply_tolerance_and_margin():
	f = lc_figures(1000, 10, 25, [{"amount_used": 400}, {"amount_used": 600}])
	assert f == {"utilised": 1000, "available": 100, "margin_amount": 250}
	assert lc_figures(1000, 0, 0, [])["available"] == 1000


from ledgerx_trade.utils.shipment import LINKABLE, split_bookable  # noqa: E402


def test_split_bookable_takes_only_real_unbooked_capitalised_costs():
	types = {"Freight": {"capitalize": 1, "expense_account": "Freight - X"}, "Bank": {"capitalize": 0, "expense_account": "Bank - X"},
	         "Duty": {"capitalize": 1, "expense_account": None}}
	rows = [
		{"name": "a", "cost_type": "Freight", "amount_company": 100, "is_estimate": 0, "booked_voucher": None},
		{"name": "b", "cost_type": "Freight", "amount_company": 50, "is_estimate": 1, "booked_voucher": None},
		{"name": "c", "cost_type": "Freight", "amount_company": 70, "is_estimate": 0, "booked_voucher": "LCV-1"},
		{"name": "d", "cost_type": "Bank", "amount_company": 30, "is_estimate": 0, "booked_voucher": None},
		{"name": "e", "cost_type": "Duty", "amount_company": 10, "is_estimate": 0, "booked_voucher": None},
	]
	book, no_account = split_bookable(rows, types)
	assert [r["name"] for r in book] == ["a"]
	assert [r["name"] for r in no_account] == ["e"]


def test_only_commercial_documents_can_be_linked():
	assert "Sales Invoice" in LINKABLE and "Purchase Receipt" in LINKABLE
	assert "Legal Matter" not in LINKABLE and "User" not in LINKABLE
