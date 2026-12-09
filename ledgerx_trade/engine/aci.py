"""Timing of the pre-arrival registration step (ACI). The number of hours is a setting, never a built-in fact."""
from datetime import timedelta

DONE = ("Submitted", "Accepted")


def aci_deadline(etd, hours):
	"""Latest moment to start the registration: departure minus the configured lead hours."""
	if etd is None or hours is None:
		return None
	return etd - timedelta(hours=float(hours))


def aci_state(status, deadline, now, warn_hours=24):
	if status == "Not required":
		return "not_applicable"
	if status in DONE:
		return "ok"
	if deadline is None:
		return "ok_for_now"
	if now > deadline:
		return "overdue"
	if (deadline - now) <= timedelta(hours=float(warn_hours)):
		return "due_soon"
	return "ok_for_now"
