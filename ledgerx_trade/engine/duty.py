"""Duty estimate (pure). The rate is entered by the user from the customs tariff; there is no built-in rate."""


def estimate(value_company, duty_pct, other_pct=0):
	for p in (duty_pct, other_pct):
		if p is None or float(p) < 0:
			raise ValueError("duty rate is missing or negative")
	v = float(value_company or 0)
	d, o = round(v * float(duty_pct) / 100, 2), round(v * float(other_pct) / 100, 2)
	return {"duty": d, "other": o, "total": round(d + o, 2)}
