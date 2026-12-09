import frappe
from frappe import _
from frappe.utils import get_datetime, getdate, now_datetime, today

from ledgerx_trade.engine.aci import aci_state
from ledgerx_trade.engine.lc import lc_alerts
from ledgerx_trade.engine.reminders import container_due, docs_due

OPEN_STATUSES = ("Draft", "Booked", "In Transit", "Arrived", "Customs Clearance")


def daily():
	"""Every reminder is independent: one failing never stops the others."""
	if not frappe.db.get_single_value("Trade Settings", "reminders_enabled"):
		return
	for name in REMINDERS:
		try:
			globals()[name]()
		except Exception:
			frappe.log_error(title=f"ledgerx_trade daily task failed: {name}")


def _setting(field, default):
	v = frappe.db.get_single_value("Trade Settings", field)
	return default if v in (None, "") else v


def _target(doctype, name, responsible=None):
	"""The person to remind: the responsible user if still enabled, else the record's creator."""
	for u in (responsible, frappe.db.get_value(doctype, name, "owner")):
		if u and frappe.db.get_value("User", u, "enabled"):
			return u
	return None


def _todo(doctype, name, text, responsible=None):
	"""One open ToDo per (record, text): running the task again the same day, or the next day, never piles them up."""
	user = _target(doctype, name, responsible)
	if not user:
		return 0
	if frappe.db.exists("ToDo", {"reference_type": doctype, "reference_name": name, "description": text, "status": "Open"}):
		return 0
	frappe.get_doc({"doctype": "ToDo", "allocated_to": user, "reference_type": doctype, "reference_name": name,
	                "description": text, "date": today(), "status": "Open", "priority": "High"}).insert(ignore_permissions=True)
	return 1


def remind_missing_documents():
	days = _setting("docs_alert_days", 5)
	for s in frappe.get_all("Trade Shipment", filters={"status": ["in", OPEN_STATUSES], "missing_documents": [">", 0]},
	                        fields=["name", "title", "eta", "arrival_date", "responsible", "missing_documents"]):
		when = s.arrival_date or (getdate(s.eta) if s.eta else None)
		if docs_due(when, getdate(today()), days):
			_todo("Trade Shipment", s.name, _("Shipment {0}: {1} required documents are still missing").format(s.title or s.name, s.missing_documents), s.responsible)


def remind_aci():
	warn = _setting("aci_warn_hours", 24)
	for s in frappe.get_all("Trade Shipment", filters={"status": ["in", OPEN_STATUSES], "direction": "Import"},
	                        fields=["name", "title", "aci_status", "aci_deadline", "responsible"]):
		state = aci_state(s.aci_status, get_datetime(s.aci_deadline) if s.aci_deadline else None, now_datetime(), warn)
		if state == "overdue":
			_todo("Trade Shipment", s.name, _("Shipment {0}: the ACI registration deadline has passed").format(s.title or s.name), s.responsible)
		elif state == "due_soon":
			_todo("Trade Shipment", s.name, _("Shipment {0}: start the ACI registration soon").format(s.title or s.name), s.responsible)


def remind_lc():
	days = _setting("lc_alert_days", 7)
	texts = {"expired": _("Letter of credit {0} has expired"), "expires_soon": _("Letter of credit {0} expires soon"),
	         "latest_shipment_passed": _("Letter of credit {0}: the latest shipment date has passed"),
	         "latest_shipment_soon": _("Letter of credit {0}: the latest shipment date is close")}
	for lc in frappe.get_all("Trade Letter of Credit", fields=["name", "lc_number", "status", "expiry_date", "latest_shipment_date"]):
		for a in lc_alerts({"status": lc.status, "expiry_date": getdate(lc.expiry_date) if lc.expiry_date else None,
		                    "latest_shipment_date": getdate(lc.latest_shipment_date) if lc.latest_shipment_date else None}, getdate(today()), days):
			_todo("Trade Letter of Credit", lc.name, texts[a].format(lc.lc_number))


def remind_containers():
	days = _setting("container_alert_days", 2)
	rows = frappe.db.sql(
		"""select c.parent, c.container_no, c.free_days_end, c.gate_out_date, c.empty_return_date, s.responsible, s.title
		from `tabTrade Container` c join `tabTrade Shipment` s on s.name = c.parent
		where c.parenttype = 'Trade Shipment' and c.demurrage_booked = 0 and c.free_days_end is not null
		and s.status in %s""", (OPEN_STATUSES,), as_dict=True)
	for c in rows:
		returned = c.empty_return_date or c.gate_out_date
		state = container_due(getdate(c.free_days_end), getdate(returned) if returned else None, getdate(today()), days)
		if state == "ends_soon":
			_todo("Trade Shipment", c.parent, _("Container {0}: the free days end on {1}").format(c.container_no, c.free_days_end), c.responsible)
		elif state == "charging":
			_todo("Trade Shipment", c.parent, _("Container {0}: the free days have ended and charges are running").format(c.container_no), c.responsible)


REMINDERS = ["remind_missing_documents", "remind_aci", "remind_lc", "remind_containers"]
