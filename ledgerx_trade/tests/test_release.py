import ast
import csv
import glob
import json
import os
import re

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _src(*p):
	with open(os.path.join(PKG, *p), encoding="utf-8") as fh:
		return fh.read()


def _arabic():
	with open(os.path.join(PKG, "translations", "ar.csv"), encoding="utf-8", newline="") as fh:
		return {r[0] for r in csv.reader(fh) if len(r) >= 2 and r[1].strip()}


def _fn(name, file="api.py"):
	return next(n for n in ast.parse(_src(file)).body if isinstance(n, ast.FunctionDef) and n.name == name)


def test_every_doctype_string_has_arabic():
	ar, missing = _arabic(), set()
	for path in glob.glob(os.path.join(PKG, "trade", "doctype", "*", "*.json")):
		doc = json.load(open(path, encoding="utf-8"))
		strings = {doc["name"]}
		for f in doc["fields"]:
			for k in ("label", "description"):
				if f.get(k):
					strings.add(f[k])
			if f["fieldtype"] == "Select":
				strings.update(o for o in (f.get("options") or "").split("\n") if o)
		missing |= {s for s in strings if s not in ar}
	assert not missing, sorted(missing)


def test_every_message_in_code_has_arabic():
	ar, missing = _arabic(), set()
	for path in glob.glob(os.path.join(PKG, "**", "*.py"), recursive=True):
		if "/tests/" in path or "/seed/" in path:
			continue
		for node in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
			if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_" and node.args \
					and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
				if node.args[0].value not in ar:
					missing.add(node.args[0].value)
	for path in glob.glob(os.path.join(PKG, "**", "*.js"), recursive=True):
		missing |= {m for m in re.findall(r'__\("([^"]+)"', open(path, encoding="utf-8").read()) if m not in ar}
	assert not missing, sorted(missing)


def test_every_write_endpoint_is_post():
	for name in ("apply_template", "add_shipment_documents", "add_duty_estimate", "book_landed_cost", "book_demurrage", "mark_hs_reviewed", "unbook_landed_cost", "create_shipment_from_crm", "open_shipment_chat"):
		assert "POST" in ast.unparse(_fn(name).decorator_list[0]), name


def test_money_endpoints_check_the_role_and_lock_the_shipment():
	for name in ("add_duty_estimate", "book_landed_cost", "book_demurrage"):
		body = ast.unparse(_fn(name))
		assert "_need_role(MONEY_ROLES)" in body and "_lock(" in body, name
	assert "for_update=True" in ast.unparse(_fn("_lock"))
	assert "_need_role(REVIEW_ROLES)" in ast.unparse(_fn("mark_hs_reviewed"))


def test_booking_a_voucher_stays_a_draft():
	calls = {n.func.attr for n in ast.walk(_fn("book_landed_cost")) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
	assert "submit" not in calls and "insert" in calls


def test_no_tariff_rate_or_fee_is_hard_coded_in_code():
	for path in glob.glob(os.path.join(PKG, "**", "*.py"), recursive=True):
		if "/tests/" in path:
			continue
		for node in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
			if isinstance(node, ast.Name) and re.search(r"(DUTY|TARIFF|FINE|PENALTY|FEE)_?(RATE|PCT|AMOUNT)?$", node.id):
				raise AssertionError((path, node.id))


def test_daily_task_isolates_each_reminder():
	body = ast.unparse(_fn("daily", "tasks.py"))
	assert "try" in body and "log_error" in body


def test_crm_and_chat_are_checked_before_acting():
	crm = ast.unparse(_fn("create_shipment_from_crm"))
	assert "has_permission('CRM Deal', 'read'" in crm and "has_permission('Trade Shipment', 'create'" in crm and "has_permission('Customer', 'create'" in crm
	chat = ast.unparse(_fn("open_shipment_chat"))
	assert "has_permission('Trade Shipment', 'read', shipment" in chat and "user=user" in chat  # only people who can open it join the room


def test_back_link_never_overwrites_another_shipments_mark():
	src = _src("trade", "doctype", "trade_shipment", "trade_shipment.py")
	assert "in_other_shipment" in src and "current != self.name" in src


def test_version_bumped():
	assert 'version__ = "0.3.0"' in _src("__init__.py")


def test_unbooking_needs_a_role_and_refuses_a_submitted_voucher():
	body = ast.unparse(_fn("unbook_landed_cost"))
	assert "_need_role" in body and "_lock(" in body and "docstatus" in body


def test_booking_refuses_to_guess_a_wrong_company_or_currency():
	body = ast.unparse(_fn("book_landed_cost"))
	assert "account_currency" in body and "company" in body


def test_every_workspace_has_the_fields_frappe_16_needs_to_show_its_home_page():
	for path in glob.glob(os.path.join(PKG, "**", "workspace", "*", "*.json"), recursive=True):
		d = json.load(open(path, encoding="utf-8"))
		assert d.get("title") == d.get("label") == d.get("name"), path
		assert d.get("type") == "Workspace" and d.get("standard") == 1, path


def test_every_dashboard_block_has_its_card_or_chart_file_and_arabic_name():
	ar = _arabic()
	for path in glob.glob(os.path.join(PKG, "**", "workspace", "*", "*.json"), recursive=True):
		ws = json.load(open(path, encoding="utf-8"))
		module_dir = os.path.dirname(os.path.dirname(os.path.dirname(path)))
		blocks = json.loads(ws["content"])
		kinds = {"number_card": ("number_card", "number_card_name", "Number Card"), "chart": ("dashboard_chart", "chart_name", "Dashboard Chart")}
		for b in blocks:
			if b["type"] not in kinds:
				continue
			folder, key, doctype = kinds[b["type"]]
			name = b["data"][key]
			slug = "".join(c.lower() if c.isalnum() else "_" for c in name).strip("_")
			doc = json.load(open(os.path.join(module_dir, folder, slug, slug + ".json"), encoding="utf-8"))
			assert doc["doctype"] == doctype and doc["name"] == name and doc["is_standard"] == 1 and doc["is_public"] == 1, name
			assert name in ar, name
			if doctype == "Dashboard Chart" and doc["chart_type"] == "Group By":
				assert doc["number_of_groups"] > 0, name
		assert {r["number_card_name"] for r in ws["number_cards"]} == {b["data"]["number_card_name"] for b in blocks if b["type"] == "number_card"}
		assert {r["chart_name"] for r in ws["charts"]} == {b["data"]["chart_name"] for b in blocks if b["type"] == "chart"}


def test_scan_handler_is_registered_read_only_and_translated():
	assert 'ledgerx_scan_handlers = ["ledgerx_trade.scan.handle"]' in _src("hooks.py")
	src = _src("scan.py")
	for bad in ("insert(", "save(", "set_value", "db.sql", "ignore_permissions", "submit("):
		assert bad not in src, bad
	rows = {r[0] for r in csv.reader(open(os.path.join(PKG, "translations", "ar.csv"), encoding="utf-8")) if r}
	for s in re.findall(r'_\("([^"]+)"\)', src):
		assert s in rows, s
