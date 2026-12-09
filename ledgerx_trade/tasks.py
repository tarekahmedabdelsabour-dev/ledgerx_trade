import frappe


def daily():
	"""Every reminder is independent: one failing never stops the others."""
	for name in REMINDERS:
		try:
			globals()[name]()
		except Exception:
			frappe.log_error(title=f"ledgerx_trade daily task failed: {name}")


REMINDERS = []
