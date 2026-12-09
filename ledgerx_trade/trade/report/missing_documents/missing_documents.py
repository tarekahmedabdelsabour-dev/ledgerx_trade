import frappe
from frappe import _

from ledgerx_trade.utils.shipment import FINISHED


def execute(filters=None):
	filters = frappe._dict(filters or {})
	f = {"status": ["not in", list(FINISHED)], "missing_documents": [">", 0]}
	for k in ("company", "direction", "responsible"):
		if filters.get(k):
			f[k] = filters[k]
	ships = frappe.get_list("Trade Shipment", filters=f, fields=["name", "title", "direction", "eta", "arrival_date", "responsible"], order_by="eta asc", limit_page_length=0)
	by = {s.name: s for s in ships}
	rows = frappe.get_all("Trade Shipment Document", filters={"parenttype": "Trade Shipment", "parent": ["in", list(by) or [""]], "required": 1, "status": "Missing"},
	                      fields=["parent", "document_type", "note"], order_by="parent, idx", limit_page_length=0)
	data = [{"shipment": r.parent, "title": by[r.parent].title, "direction": by[r.parent].direction, "eta": by[r.parent].eta,
	         "arrival_date": by[r.parent].arrival_date, "responsible": by[r.parent].responsible, "document_type": r.document_type, "note": r.note} for r in rows]
	columns = [
		{"label": _("Shipment"), "fieldname": "shipment", "fieldtype": "Link", "options": "Trade Shipment", "width": 150},
		{"label": _("Title"), "fieldname": "title", "fieldtype": "Data", "width": 160},
		{"label": _("Direction"), "fieldname": "direction", "fieldtype": "Data", "width": 80},
		{"label": _("Arrival (ETA)"), "fieldname": "eta", "fieldtype": "Datetime", "width": 150},
		{"label": _("Actual Arrival"), "fieldname": "arrival_date", "fieldtype": "Date", "width": 110},
		{"label": _("Document Type"), "fieldname": "document_type", "fieldtype": "Link", "options": "Trade Document Type", "width": 190},
		{"label": _("Responsible"), "fieldname": "responsible", "fieldtype": "Link", "options": "User", "width": 160},
		{"label": _("Note"), "fieldname": "note", "fieldtype": "Data", "width": 160},
	]
	return columns, data
