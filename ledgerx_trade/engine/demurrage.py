"""Container waiting charges from a shipping line's tiered tariff (pure). Tiers count chargeable days from 1."""
from datetime import timedelta


def free_days_end(discharge, free_days):
	"""First day on which charges can start: discharge date + free days."""
	if discharge is None:
		return None
	return discharge + timedelta(days=int(free_days or 0))


def demurrage(discharge, end, free_days, tiers):
	empty = {"days": 0, "amount": 0.0, "breakdown": [], "uncovered": 0}
	if discharge is None or end is None:
		return dict(empty)
	chargeable = (end - discharge).days - int(free_days or 0)
	if chargeable <= 0:
		return dict(empty)
	rows = sorted(({"from_day": int(t["from_day"]), "to_day": int(t.get("to_day") or 0), "rate": float(t["rate"])} for t in tiers or ()),
	              key=lambda t: t["from_day"])
	amount, breakdown, covered, next_day = 0.0, [], 0, 1
	for t in rows:
		hi = t["to_day"] or chargeable  # 0 = open ended
		lo, hi = max(t["from_day"], next_day), min(hi, chargeable)  # a day is charged by one tier only
		n = hi - lo + 1
		if n <= 0:
			continue
		amount += n * t["rate"]
		covered += n
		next_day = hi + 1
		breakdown.append({"from_day": lo, "to_day": hi, "days": n, "rate": t["rate"], "amount": round(n * t["rate"], 2)})
	return {"days": chargeable, "amount": round(amount, 2), "breakdown": breakdown, "uncovered": chargeable - covered}
