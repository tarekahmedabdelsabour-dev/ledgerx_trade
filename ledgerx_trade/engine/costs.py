"""Money rules for a shipment (pure, no frappe)."""


def to_company(amount, rate, same_currency):
	"""Amount in company currency. A foreign amount with no usable rate is an error: it must never become 0."""
	if same_currency:
		return round(float(amount or 0), 2)
	try:
		r = float(rate)
	except (TypeError, ValueError):
		r = 0.0
	if r <= 0:
		raise ValueError("exchange rate is missing")
	return round(float(amount or 0) * r, 2)


def profit(revenue, goods, costs):
	"""Profit of one shipment: sales - goods - costs (a cost may be negative, e.g. a favourable exchange difference)."""
	rev, gd, cs = float(revenue or 0), float(goods or 0), float(costs or 0)
	p = round(rev - gd - cs, 2)  # round once, at the end, so cents do not drift
	return {"revenue": round(rev, 2), "goods": round(gd, 2), "costs": round(cs, 2), "profit": p,
	        "margin_pct": round(p / rev * 100, 2) if rev else None}
