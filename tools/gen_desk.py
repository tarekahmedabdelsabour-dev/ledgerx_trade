"""Writes the workspace, sidebar, dock and icon files for the Trade tile (route /desk/trade).
Run from the repo root: python3 tools/gen_desk.py"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "ledgerx_trade")
STAMP = "2026-12-12 07:00:00.000000"
APP, MODULE, TITLE = "ledgerx_trade", "Trade", "Trade"

# (label, link_to, link_type, icon, report_ref_doctype)
ITEMS = [
	("Trade Shipment", "Trade Shipment", "DocType", "ship", None),
	("Trade Letter of Credit", "Trade Letter of Credit", "DocType", "university", None),
	("Shipment Profitability", "Shipment Profitability", "Report", "trending-up", "Trade Shipment"),
	("Missing Documents", "Missing Documents", "Report", "file-warning", "Trade Shipment"),
	("Trade HS Code", "Trade HS Code", "DocType", "barcode", None),
	("Trade Document Type", "Trade Document Type", "DocType", "file", None),
	("Trade Document Template", "Trade Document Template", "DocType", "list", None),
	("Trade Cost Type", "Trade Cost Type", "DocType", "coins", None),
	("Trade Demurrage Tariff", "Trade Demurrage Tariff", "DocType", "clock", None),
	("Trade Settings", "Trade Settings", "DocType", "settings", None),
]


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dash  # noqa: E402

CARDS = [('Trade Open Shipments', 'Trade Shipment', [('status', 'not in', ['Delivered', 'Closed', 'Cancelled'])]), ('Trade Shipments In Transit', 'Trade Shipment', [('status', '=', 'In Transit')]), ('Trade Shipments Missing Documents', 'Trade Shipment', [('missing_documents', '>', 0), ('status', 'not in', ['Delivered', 'Closed', 'Cancelled'])]), ('Trade Open Letters of Credit', 'Trade Letter of Credit', [('status', 'in', ['Issued', 'Amended', 'Documents Presented', 'Accepted'])])]
CHARTS = [{'name': 'Trade Shipments by Status', 'doctype': 'Trade Shipment', 'kind': 'group', 'by': 'status', 'type': 'Donut'}, {'name': 'Trade Shipments by Direction', 'doctype': 'Trade Shipment', 'kind': 'group', 'by': 'direction', 'type': 'Pie'}, {'name': 'Trade Shipments per Month', 'doctype': 'Trade Shipment', 'kind': 'Count', 'date': 'creation', 'timespan': 'Last Year', 'interval': 'Monthly', 'type': 'Bar', 'col': 12}]


def dump(path, data):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "w", encoding="utf-8") as fh:
		json.dump(data, fh, indent=1, ensure_ascii=False)
		fh.write("\n")


def shortcuts():
	out = []
	for label, link, kind, _icon, ref in ITEMS:
		s = {"label": label, "link_to": link, "type": kind}
		if kind == "DocType":
			s["doc_view"] = "List"
		else:
			s["report_ref_doctype"] = ref
		out.append(s)
	return out


content = [{"id": "tr_header", "type": "header", "data": {"text": '<span class="h4"><b>Trade</b></span>', "col": 12}}]
dash_blocks, nc_rows, ch_rows = dash.build(os.path.join(PKG, "trade"), MODULE, STAMP, "tr", CARDS, CHARTS)
content.extend(dash_blocks)
for i, (label, *_rest) in enumerate(ITEMS):
	content.append({"id": f"tr_sc_{i}", "type": "shortcut", "data": {"shortcut_name": label, "col": 3}})

dump(os.path.join(PKG, "trade", "workspace", "trade", "trade.json"), {
	"charts": ch_rows, "content": json.dumps(content), "creation": STAMP, "custom_blocks": [], "docstatus": 0, "doctype": "Workspace",
	"for_user": "", "hide_custom": 1, "icon": "ship", "idx": 1, "is_hidden": 0, "label": TITLE, "title": TITLE, "type": "Workspace", "standard": 1, "links": [],
	"modified": STAMP, "modified_by": "Administrator", "module": MODULE, "name": TITLE, "number_cards": nc_rows,
	"owner": "Administrator", "parent_page": "", "public": 1, "quick_lists": [], "roles": [], "sequence_id": 31.0,
	"shortcuts": shortcuts(),
})

items = [{"child": 0, "collapsible": 1, "doctype": "Sidebar Item", "icon": "house", "idx": 1, "indent": 0, "keep_closed": 0,
          "label": "Home", "link_to": TITLE, "link_type": "Workspace", "parentfield": "items", "parenttype": "Sidebar",
          "show_arrow": 0, "type": "Link"}]
for n, (label, link, kind, icon, _ref) in enumerate(ITEMS, start=2):
	items.append({"child": 0, "collapsible": 1, "doctype": "Sidebar Item", "icon": icon, "idx": n, "indent": 0, "keep_closed": 0,
	              "label": label, "link_to": link, "link_type": kind, "parentfield": "items", "parenttype": "Sidebar",
	              "show_arrow": 0, "type": "Link"})
dump(os.path.join(PKG, "sidebar", "trade", "trade.json"), {
	"app": APP, "doctype": "Sidebar", "header_icon": "ship", "items": items, "module": MODULE, "name": TITLE,
	"standard": 1, "title": TITLE,
})

dump(os.path.join(PKG, "dock", APP, APP + ".json"), {
	"app": APP, "creation": STAMP, "docstatus": 0, "doctype": "Dock", "idx": 0,
	"items": [{"added": 0, "hidden": 0, "icon": "ship-soft", "link_to": TITLE, "link_type": "Sidebar", "title": TITLE}],
	"modified": STAMP, "modified_by": "Administrator", "name": APP, "owner": "Administrator", "standard": 1,
})

os.makedirs(os.path.join(PKG, "public", "icons"), exist_ok=True)
with open(os.path.join(PKG, "public", "icons", "module-icons.svg"), "w", encoding="utf-8") as fh:
	fh.write('''<?xml version="1.0" encoding="UTF-8"?>
<svg id="ledgerx-trade-symbols" aria-hidden="true" style="display: none;" class="icon" xmlns="http://www.w3.org/2000/svg">
	<style>.lx-l{fill:var(--duotone-light,#cbd5e1);stroke:none}.lx-d{fill:none;stroke:var(--duotone-dark,#475569);stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}</style>
	<symbol id="icon-ship-soft" viewBox="0 0 24 24"><rect x="2" y="3" width="20" height="18" rx="5" class="lx-l"/><path d="M4 15l1.5 3h13L20 15zM7 15V10h10v5M12 10V6M12 6h3" class="lx-d"/></symbol>
</svg>
''')
