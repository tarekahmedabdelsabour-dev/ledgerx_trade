import frappe
from frappe import _
from frappe.utils import get_datetime, getdate, now_datetime, today

from ledgerx_trade.engine.aci import aci_state
from ledgerx_trade.engine.lc import lc_alerts
from ledgerx_trade.engine.reminders import container_due, docs_due
from ledgerx_trade.utils.shipment import FINISHED, todo_key

OPEN = ["not in", list(FINISHED)]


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


def _todo(doctype, name, key, text, responsible=None):
	"""One open ToDo per (record, key). The key sits inside the text, so it is found again however Frappe cleans the text."""
	user = _target(doctype, name, responsible)
	if not user:
		return 0
	marker = todo_key(key, name)
	if frappe.db.exists("ToDo", {"reference_type": doctype, "reference_name": name, "status": "Open", "description": ["like", f"%{marker}%"]}):
		return 0
	text = f"{text} {marker}"
	frappe.get_doc({"doctype": "ToDo", "allocated_to": user, "reference_type": doctype, "reference_name": name,
	                "description": text, "date": today(), "status": "Open", "priority": "High"}).insert(ignore_permissions=True)
	return 1


def _each(rows, fn):
	"""One bad record is logged and skipped; it never stops the reminders for the others."""
	for r in rows:
		try:
			fn(r)
		except Exception:
			frappe.log_error(title="ledgerx_trade reminder failed for one record")


def remind_missing_documents():
	days = _setting("docs_alert_days", 5)

	def one(s):
		when = s.arrival_date or (getdate(s.eta) if s.eta else None)
		if docs_due(when, getdate(today()), days):
			_todo("Trade Shipment", s.name, "docs", _("Shipment {0}: {1} required documents are still missing").format(s.title or s.name, s.missing_documents), s.responsible)

	_each(frappe.get_all("Trade Shipment", filters={"status": OPEN, "missing_documents": [">", 0]},
	                     fields=["name", "title", "eta", "arrival_date", "responsible", "missing_documents"]), one)


def remind_aci():
	warn = _setting("aci_warn_hours", 24)

	def one(s):
		state = aci_state(s.aci_status, get_datetime(s.aci_deadline) if s.aci_deadline else None, now_datetime(), warn)
		if state == "overdue":
			_todo("Trade Shipment", s.name, "aci_overdue", _("Shipment {0}: the ACI registration deadline has passed").format(s.title or s.name), s.responsible)
		elif state == "due_soon":
			_todo("Trade Shipment", s.name, "aci_soon", _("Shipment {0}: start the ACI registration soon").format(s.title or s.name), s.responsible)

	_each(frappe.get_all("Trade Shipment", filters={"status": OPEN, "direction": "Import"},
	                     fields=["name", "title", "aci_status", "aci_deadline", "responsible"]), one)


def remind_lc():
	days = _setting("lc_alert_days", 7)
	texts = {"expired": _("Letter of credit {0} has expired"), "expires_soon": _("Letter of credit {0} expires soon"),
	         "latest_shipment_passed": _("Letter of credit {0}: the latest shipment date has passed"),
	         "latest_shipment_soon": _("Letter of credit {0}: the latest shipment date is close")}

	def one(lc):
		for a in lc_alerts({"status": lc.status, "expiry_date": getdate(lc.expiry_date) if lc.expiry_date else None,
		                    "latest_shipment_date": getdate(lc.latest_shipment_date) if lc.latest_shipment_date else None}, getdate(today()), days):
			_todo("Trade Letter of Credit", lc.name, a, texts[a].format(lc.lc_number))

	_each(frappe.get_all("Trade Letter of Credit", fields=["name", "lc_number", "status", "expiry_date", "latest_shipment_date"]), one)


def remind_containers():
	days = _setting("container_alert_days", 2)
	rows = frappe.db.sql(
		"""select c.name as row_name, c.parent, c.container_no, c.free_days_end, c.gate_out_date, c.empty_return_date, s.responsible
		from `tabTrade Container` c join `tabTrade Shipment` s on s.name = c.parent
		where c.parenttype = 'Trade Shipment' and c.demurrage_booked = 0 and c.free_days_end is not null
		and s.status not in %s""", (tuple(FINISHED),), as_dict=True)

	def one(c):
		returned = c.empty_return_date or c.gate_out_date
		state = container_due(getdate(c.free_days_end), getdate(returned) if returned else None, getdate(today()), days)
		if state == "ends_soon":
			_todo("Trade Shipment", c.parent, f"cont_soon_{c.row_name}", _("Container {0}: the free days end on {1}").format(c.container_no, c.free_days_end), c.responsible)
		elif state == "charging":
			_todo("Trade Shipment", c.parent, f"cont_charge_{c.row_name}", _("Container {0}: the free days have ended and charges are running").format(c.container_no), c.responsible)

	_each(rows, one)


REMINDERS = ["remind_missing_documents", "remind_aci", "remind_lc", "remind_containers"]
