"""Scanner handler: the scanner app asks every installed module "is this code yours?".
Read-only. A reference is looked up as a shipment name, B-L number, ACID number, declaration
number or container number; two shipments never share an answer (an unclear code gets no answer)."""
import frappe
from frappe import _

from ledgerx_trade.engine.scan_codes import parse

_FIELDS = ("bl_number", "acid_number", "nafeza_declaration_no", "customs_declaration_no", "ucr_number")


def _find(kind, value):
	if kind == "name":
		return value if frappe.db.exists("Trade Shipment", value) else None
	found = set()
	for field in _FIELDS:
		found.update(frappe.get_all("Trade Shipment", filters={field: value}, pluck="name", limit_page_length=3))
	found.update(frappe.get_all("Trade Container", filters={"container_no": value, "parenttype": "Trade Shipment"}, pluck="parent", limit_page_length=3))
	return found.pop() if len(found) == 1 else None


def handle(code):
	parsed = parse(code)
	if not parsed:
		return None
	name = _find(*parsed)
	if not name:
		return None
	row = frappe.db.get_value("Trade Shipment", name, ["title", "direction", "status", "eta", "port_of_discharge", "customs_status", "missing_documents"], as_dict=True)
	lines = [
		{"label": _("Shipment"), "value": name},
		{"label": _("Direction"), "value": _(row.direction or "")},
		{"label": _("Status"), "value": _(row.status or "")},
	]
	if row.port_of_discharge:
		lines.append({"label": _("Port of Discharge"), "value": row.port_of_discharge})
	if row.eta:
		lines.append({"label": _("Arrival (ETA)"), "value": str(row.eta)[:16]})
	if row.customs_status:
		lines.append({"label": _("Customs Clearance"), "value": _(row.customs_status)})
	if row.missing_documents:
		lines.append({"label": _("Missing Required Documents"), "value": str(row.missing_documents)})
	return {"kind": "Trade", "title": row.title or name, "lines": lines, "open": {"doctype": "Trade Shipment", "name": name}}
