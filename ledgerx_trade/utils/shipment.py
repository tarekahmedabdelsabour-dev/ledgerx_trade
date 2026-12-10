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


def cost_rows(rows, company_currency, shipment_currency, shipment_rate, categories=None):
	"""Each cost in company currency. A foreign cost with no usable rate stops the save, naming the row.

	An estimate is left out of the total once a real (non-estimate) cost of the same category exists, so duty is never counted twice."""
	categories = categories or {}
	real = {categories.get(r.get("cost_type")) for r in rows or () if not r.get("is_estimate")} - {None}
	out, total = [], 0.0
	for i, r in enumerate(rows or (), start=1):
		cur = r.get("currency") or shipment_currency
		rate = _rate_for(cur, company_currency, shipment_currency, r.get("exchange_rate"), shipment_rate)
		try:
			amt = to_company(r.get("amount"), rate, cur == company_currency)
		except ValueError:
			raise ValueError(f"cost row {i}: exchange rate is missing") from None
		out.append({"amount_company": amt})
		if r.get("is_estimate") and categories.get(r.get("cost_type")) in real:
			continue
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


LINKABLE = ("Car", "Purchase Order", "Purchase Receipt", "Purchase Invoice", "Sales Order", "Sales Invoice", "Delivery Note",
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


FINISHED = ("Delivered", "Closed", "Cancelled")  # every other status is still open for reminders and reports

SIZE_GROUP = {"20GP": "20ft", "20RF": "20ft", "40GP": "40ft", "40HC": "40ft", "40RF": "40ft"}


def booked_row_problems(old_rows, new_rows):
	"""Messages for any change to a booked cost row. The server enforces this: read-only fields are not enforced for API writes."""
	out = []
	new = {r.get("name"): r for r in new_rows or ()}
	for o in old_rows or ():
		if not o.get("booked_voucher"):
			continue
		n = new.get(o.get("name"))
		if n is None:
			out.append(f"deleted:{o['name']}")
			continue
		for f in ("booked_voucher", "cost_type", "amount", "currency", "exchange_rate", "is_estimate"):
			if (o.get(f) or 0) != (n.get(f) or 0) and (o.get(f) or "") != (n.get(f) or ""):
				out.append(f"{f}:{o['name']}")
	known = {o.get("name") for o in old_rows or ()}
	for n in new_rows or ():
		if n.get("booked_voucher") and n.get("name") not in known:
			out.append(f"new_booked:{n.get('name')}")
	return out


def tiers_for_size(tiers, container_size):
	"""Tiers that apply to this container: those for 'Any' and for its own size group ('Other' sizes only match 'Any')."""
	group = SIZE_GROUP.get(container_size)
	return [t for t in tiers or () if t.get("size_group") in (None, "", "Any", group)]


def tier_problems(tiers):
	out = []
	rows = sorted(tiers or (), key=lambda t: int(t.get("from_day") or 0))
	last_to = 0
	for t in rows:
		lo, hi = int(t.get("from_day") or 0), int(t.get("to_day") or 0)
		if lo < 1:
			out.append("from_day")
		if hi and hi < lo:
			out.append("to_before_from")
		if float(t.get("rate") or 0) < 0:
			out.append("negative_rate")
		if last_to and lo <= last_to:
			out.append("overlap")
		last_to = hi or last_to
	return out


def container_charge(discharge, end, free_days, tiers, container_size):
	from ledgerx_trade.engine.demurrage import demurrage

	return demurrage(discharge, end, free_days, tiers_for_size(tiers, container_size))


def resolve_free_days(row_days, tariff_days, settings_days):
	"""First positive value among the container, its tariff and the settings. None means nobody said: never invent one."""
	for v in (row_days, tariff_days, settings_days):
		if v and int(v) > 0:
			return int(v)
	return None


def can_review(duty_pct, other_pct, duty_free):
	"""A rate may be marked reviewed only if a real rate was entered, or it was explicitly declared duty free (and has no rate)."""
	has_rate = bool(float(duty_pct or 0) or float(other_pct or 0))
	return (has_rate and not duty_free) or (bool(duty_free) and not has_rate)


def todo_key(kind, ref):
	"""A stable marker kept inside a reminder's text so the same reminder is recognised later, however the text is cleaned."""
	safe = "".join(ch for ch in str(ref) if ch.isalnum() or ch in "-_")
	return f"[trd:{kind}:{safe}]"
