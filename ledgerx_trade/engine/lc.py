"""Letter of credit rules (pure). Dates and percentages come from the credit's own terms; nothing is assumed."""
from datetime import timedelta

CLOSED = ("Paid", "Cancelled", "Expired", "Documents Presented", "Accepted")  # no date alerts once documents are with the bank


def balance(amount, tolerance_pct, utilised):
	mx = round(float(amount or 0) * (1 + float(tolerance_pct or 0) / 100), 2)
	avail = round(mx - float(utilised or 0), 2)
	return {"max_allowed": mx, "available": avail, "over": avail < 0}


def presentation_deadline(shipment_date, days, expiry):
	"""Last day to present documents: shipment date + the credit's presentation days, never later than expiry."""
	if shipment_date is None:
		return None
	dl = shipment_date + timedelta(days=int(days)) if days else None
	if dl is None:
		return expiry
	return min(dl, expiry) if expiry else dl


def lc_problems(lc):
	out = []
	if not float(lc.get("amount") or 0):
		out.append("amount_missing")
	issue, expiry, latest = lc.get("issue_date"), lc.get("expiry_date"), lc.get("latest_shipment_date")
	if issue and expiry and expiry < issue:
		out.append("expiry_before_issue")
	if expiry and latest and latest > expiry:
		out.append("latest_shipment_after_expiry")
	if balance(lc.get("amount"), lc.get("tolerance_pct"), lc.get("utilised"))["over"]:
		out.append("over_utilised")
	return out


def lc_alerts(lc, today, days):
	if lc.get("status") in CLOSED:
		return []
	out = []
	expiry, latest = lc.get("expiry_date"), lc.get("latest_shipment_date")
	soon = today + timedelta(days=int(days))
	if expiry:
		if expiry < today:
			out.append("expired")
		elif expiry <= soon:
			out.append("expires_soon")
	if latest:
		if latest < today:
			out.append("latest_shipment_passed")
		elif latest <= soon:
			out.append("latest_shipment_soon")
	return out
