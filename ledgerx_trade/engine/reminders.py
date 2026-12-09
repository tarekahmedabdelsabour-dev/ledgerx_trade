"""When a reminder is due (pure). The day counts are settings, passed in."""
from datetime import timedelta


def docs_due(eta, today, days):
	"""Missing documents matter once the goods are within `days` of arriving, or have already arrived."""
	return eta is not None and eta <= today + timedelta(days=int(days))


def container_due(free_days_end, returned_on, today, days):
	"""'ends_soon' while free days are about to end, 'charging' once they have, None when nothing is needed."""
	if free_days_end is None or returned_on is not None:
		return None
	if free_days_end < today:
		return "charging"
	if free_days_end <= today + timedelta(days=int(days)):
		return "ends_soon"
	return None
