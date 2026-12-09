"""Shipment arithmetic (pure). Row data comes in as dicts and goes out as dicts; the controller only copies values."""
from ledgerx_trade.engine.costs import to_company
from ledgerx_trade.engine.duty import estimate
from ledgerx_trade.engine.lc import balance


def _rate_for(currency, company_currency, shipment_currency, row_rate, shipment_rate):
	if currency == company_currency:
		return None
	if row_rate:
		return row_rate
	return shipment_rate if currency == shipment_currency else None


def cost_rows(rows, company_currency, shipment_currency, shipment_rate):
	"""Each cost in company currency. A foreign cost with no usable rate stops the save, naming the row."""
	out, total = [], 0.0
	for i, r in enumerate(rows or (), start=1):
		cur = r.get("currency") or shipment_currency
		rate = _rate_for(cur, company_currency, shipment_currency, r.get("exchange_rate"), shipment_rate)
		try:
			amt = to_company(r.get("amount"), rate, cur == company_currency)
		except ValueError:
			raise ValueError(f"cost row {i}: exchange rate is missing") from None
		out.append({"amount_company": amt})
		total += amt
	return out, round(total, 2)


def item_rows(items, hs_rates, company_currency, shipment_currency, shipment_rate):
	"""Estimated duty per item. An item with no reviewed HS rate is flagged and left at 0, never silently priced."""
	out, total = [], 0.0
	for r in items or ():
		hs = hs_rates.get(r.get("hs_code")) if r.get("hs_code") else None
		if not hs or hs.get("review_status") != "Reviewed" or hs.get("customs_duty_pct") is None:
			out.append({"duty_estimate": 0.0, "unreviewed": 1})
			continue
		value = to_company(r.get("value"), shipment_rate, shipment_currency == company_currency)
		d = estimate(value, hs.get("customs_duty_pct"), hs.get("other_taxes_pct") or 0)["total"]
		out.append({"duty_estimate": d, "unreviewed": 0})
		total += d
	return out, round(total, 2)


def lc_figures(amount, tolerance_pct, margin_pct, shipments):
	utilised = round(sum(float(s.get("amount_used") or 0) for s in shipments or ()), 2)
	b = balance(amount, tolerance_pct, utilised)
	return {"utilised": utilised, "available": b["available"], "margin_amount": round(float(amount or 0) * float(margin_pct or 0) / 100, 2)}


LINKABLE = ("Purchase Order", "Purchase Receipt", "Purchase Invoice", "Sales Order", "Sales Invoice", "Delivery Note",
            "Landed Cost Voucher", "Payment Entry", "Journal Entry")


def split_bookable(rows, cost_types):
	"""(to book, held back for want of an expense account). Estimates, booked rows and non-capitalised costs are left out."""
	book, no_account = [], []
	for r in rows or ():
		t = cost_types.get(r.get("cost_type")) or {}
		if r.get("is_estimate") or r.get("booked_voucher") or not t.get("capitalize"):
			continue
		(book if t.get("expense_account") else no_account).append(r)
	return book, no_account
