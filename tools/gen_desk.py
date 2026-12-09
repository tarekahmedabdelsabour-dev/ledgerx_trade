"""Writes the workspace, sidebar, dock and icon files for the Legal Practice tile (route /desk/legal-practice).
Run from the repo root: python3 tools/gen_desk.py"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "ledgerx_legal")
STAMP = "2026-12-07 06:00:00.000000"
APP, MODULE, TITLE = "ledgerx_legal", "Legal Practice", "Legal Practice"

# (label, link_to, link_type, icon, report_ref_doctype)
ITEMS = [
	("Legal Matter", "Legal Matter", "DocType", "briefcase", None),
	("Legal Party", "Legal Party", "DocType", "users", None),
	("Court Case", "Court Case", "DocType", "gavel", None),
	("Legal Case File", "Legal Case File", "DocType", "folder", None),
	("Legal Case Document", "Legal Case Document", "DocType", "file", None),
	("Legal Hearing", "Legal Hearing", "DocType", "calendar", None),
	("Legal Deadline", "Legal Deadline", "DocType", "clock", None),
	("Legal Fee Agreement", "Legal Fee Agreement", "DocType", "handshake", None),
	("Legal Expense", "Legal Expense", "DocType", "receipt", None),
	("Legal Trust Account", "Legal Trust Account", "DocType", "lock", None),
	("Legal Trust Transaction", "Legal Trust Transaction", "DocType", "arrow-left-right", None),
	("Matter Profitability", "Matter Profitability", "Report", "trending-up", "Legal Matter"),
	("Legal Jurisdiction", "Legal Jurisdiction", "DocType", "scale", None),
	("Legal Deadline Rule", "Legal Deadline Rule", "DocType", "hourglass", None),
	("Legal Access Log", "Legal Access Log", "DocType", "eye", None),
	("Legal Settings", "Legal Settings", "DocType", "settings", None),
]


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


content = [{"id": "lp_header", "type": "header", "data": {"text": '<span class="h4"><b>Legal Practice</b></span>', "col": 12}}]
for i, (label, *_rest) in enumerate(ITEMS):
	content.append({"id": f"lp_sc_{i}", "type": "shortcut", "data": {"shortcut_name": label, "col": 3}})

dump(os.path.join(PKG, "legal_practice", "workspace", "legal_practice", "legal_practice.json"), {
	"charts": [], "content": json.dumps(content), "creation": STAMP, "custom_blocks": [], "docstatus": 0, "doctype": "Workspace",
	"for_user": "", "hide_custom": 1, "icon": "scale", "idx": 1, "is_hidden": 0, "label": TITLE, "links": [],
	"modified": STAMP, "modified_by": "Administrator", "module": MODULE, "name": TITLE, "number_cards": [],
	"owner": "Administrator", "parent_page": "", "public": 1, "quick_lists": [], "roles": [], "sequence_id": 30.0,
	"shortcuts": shortcuts(),
})

items = [{"child": 0, "collapsible": 1, "doctype": "Sidebar Item", "icon": "house", "idx": 1, "indent": 0, "keep_closed": 0,
          "label": "Home", "link_to": TITLE, "link_type": "Workspace", "parentfield": "items", "parenttype": "Sidebar",
          "show_arrow": 0, "type": "Link"}]
for n, (label, link, kind, icon, _ref) in enumerate(ITEMS, start=2):
	items.append({"child": 0, "collapsible": 1, "doctype": "Sidebar Item", "icon": icon, "idx": n, "indent": 0, "keep_closed": 0,
	              "label": label, "link_to": link, "link_type": kind, "parentfield": "items", "parenttype": "Sidebar",
	              "show_arrow": 0, "type": "Link"})
dump(os.path.join(PKG, "sidebar", "legal_practice", "legal_practice.json"), {
	"app": APP, "doctype": "Sidebar", "header_icon": "scale", "items": items, "module": MODULE, "name": TITLE,
	"standard": 1, "title": TITLE,
})

dump(os.path.join(PKG, "dock", APP, APP + ".json"), {
	"app": APP, "creation": STAMP, "docstatus": 0, "doctype": "Dock", "idx": 0,
	"items": [{"added": 0, "hidden": 0, "icon": "scale-soft", "link_to": TITLE, "link_type": "Sidebar", "title": TITLE}],
	"modified": STAMP, "modified_by": "Administrator", "name": APP, "owner": "Administrator", "standard": 1,
})

os.makedirs(os.path.join(PKG, "public", "icons"), exist_ok=True)
with open(os.path.join(PKG, "public", "icons", "module-icons.svg"), "w", encoding="utf-8") as fh:
	fh.write('''<?xml version="1.0" encoding="UTF-8"?>
<svg id="ledgerx-legal-symbols" aria-hidden="true" style="display: none;" class="icon" xmlns="http://www.w3.org/2000/svg">
	<style>.lx-l{fill:var(--duotone-light,#cbd5e1);stroke:none}.lx-d{fill:none;stroke:var(--duotone-dark,#475569);stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}</style>
	<symbol id="icon-scale-soft" viewBox="0 0 24 24"><rect x="2" y="3" width="20" height="18" rx="5" class="lx-l"/><path d="M12 6v12M8 18h8M6 8h12M6 8l-2 5a2.5 2.5 0 005 0L6 8zM18 8l-2 5a2.5 2.5 0 005 0l-3-5z" class="lx-d"/></symbol>
</svg>
''')
