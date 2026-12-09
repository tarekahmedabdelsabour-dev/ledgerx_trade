import frappe
from frappe import _

from ledgerx_trade.utils.report import profit_rows


def execute(filters=None):
	filters = frappe._dict(filters or {})
	f = {}
	for k in ("company", "direction", "status"):
		if filters.get(k):
			f[k] = filters[k]
	if filters.get("from_date"):
		f["creation"] = [">=", filters.from_date]
	if filters.get("to_date"):
		f["creation"] = ["<=", filters.to_date + " 23:59:59"] if not filters.get("from_date") else ["between", [filters.from_date, filters.to_date + " 23:59:59"]]
	ships = frappe.get_list("Trade Shipment", filters=f, fields=["name", "title", "direction", "status", "currency", "total_costs", "company"], limit_page_length=0)
	names = [s.name for s in ships]
	links = frappe.get_all("Trade Shipment Link", filters={"parenttype": "Trade Shipment", "parent": ["in", names or [""]],
	                       "reference_doctype": ["in", ["Sales Invoice", "Purchase Invoice"]]}, fields=["parent", "reference_doctype", "reference_name"], limit_page_length=0)
	inv = {}
	for dt in ("Sales Invoice", "Purchase Invoice"):  # get_list keeps each user to the invoices they may read
		wanted = [l.reference_name for l in links if l.reference_doctype == dt]
		if wanted:
			for r in frappe.get_list(dt, filters={"name": ["in", wanted], "docstatus": 1}, fields=["name", "base_net_total"], limit_page_length=0):
				inv[(dt, r.name)] = r.base_net_total or 0
	rows = profit_rows([s for s in ships], [(l.parent, l.reference_doctype, l.reference_name) for l in links], inv)
	meta = {s.name: s for s in ships}
	data = []
	for r in rows:
		s = meta[r["name"]]
		data.append({"currency": frappe.get_cached_value("Company", s.company, "default_currency"), "shipment": s.name, "title": s.title, "direction": s.direction, "status": s.status, "revenue": r["revenue"], "goods": r["goods"],
		             "costs": r["costs"], "profit": r["profit"], "margin_pct": r["margin_pct"],
		             "note": _("No sales invoice linked") if r["no_sales_invoice"] else ""})
	columns = [
		{"label": _("Shipment"), "fieldname": "shipment", "fieldtype": "Link", "options": "Trade Shipment", "width": 150},
		{"label": _("Title"), "fieldname": "title", "fieldtype": "Data", "width": 160},
		{"label": _("Direction"), "fieldname": "direction", "fieldtype": "Data", "width": 80},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{"label": _("Revenue"), "fieldname": "revenue", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Goods"), "fieldname": "goods", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Costs"), "fieldname": "costs", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Profit"), "fieldname": "profit", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Margin %"), "fieldname": "margin_pct", "fieldtype": "Percent", "width": 90},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 80},
		{"label": _("Note"), "fieldname": "note", "fieldtype": "Data", "width": 180},
	]
	return columns, data
