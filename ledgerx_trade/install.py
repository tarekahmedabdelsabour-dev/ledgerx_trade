import frappe

MODULE = "Trade"
ROLES = ("Trade Admin", "Trade Manager", "Trade Staff", "Trade Accountant", "Trade Customs Reviewer")


def check_app_permission():
	if frappe.session.user == "Administrator":
		return True
	return bool(set(frappe.get_roles()) & (set(ROLES) | {"System Manager"}))


def ensure_modules():
	if not frappe.db.exists("Module Def", MODULE):
		frappe.get_doc({"doctype": "Module Def", "module_name": MODULE, "app_name": "ledgerx_trade"}).insert(ignore_permissions=True)


def ensure_roles():
	for role in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)


def _run(fn):
	"""One failing step must never abort install/migrate: log it and continue."""
	try:
		fn()
		frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"ledgerx_trade install step failed: {getattr(fn, '__name__', fn)}")


def custom_fields():
	from ledgerx_trade.utils.links import BACKLINKED

	out = {"Item": [dict(fieldname="trade_hs_code", fieldtype="Link", options="Trade HS Code", label="HS Code", insert_after="item_group", in_standard_filter=1)]}
	for dt in BACKLINKED:  # the shipment shows on the linked document too (set by the shipment, never typed)
		field = dict(fieldname="trade_shipment", fieldtype="Link", options="Trade Shipment", label="Trade Shipment", read_only=1, no_copy=1, in_standard_filter=1)
		if frappe.get_meta(dt).has_field("company"):
			field["insert_after"] = "company"
		out[dt] = [field]
	if frappe.db.exists("DocType", "CRM Deal"):
		out["Trade Shipment"] = [dict(fieldname="crm_deal", fieldtype="Link", options="CRM Deal", label="CRM Deal", read_only=1, no_copy=1, insert_after="customer")]
	return out


def ensure_custom_fields():
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields(custom_fields(), update=True)


def seed_defaults():
	"""Idempotent: creates what is missing, never edits or re-creates anything the user changed or deleted afterwards."""
	from ledgerx_trade.seed.defaults import COST_TYPES, DOCUMENT_TYPES, TEMPLATES

	if frappe.db.get_single_value("Trade Settings", "seeded"):
		return
	for name, applies in DOCUMENT_TYPES:
		if not frappe.db.exists("Trade Document Type", name):
			frappe.get_doc({"doctype": "Trade Document Type", "document_name": name, "applies_to": applies}).insert(ignore_permissions=True)
	for name, (direction, rows) in TEMPLATES.items():
		if not frappe.db.exists("Trade Document Template", name):
			frappe.get_doc({"doctype": "Trade Document Template", "template_name": name, "direction": direction,
			                "items": [{"document_type": d, "required": r} for d, r in rows]}).insert(ignore_permissions=True)
	for name, (category, cap) in COST_TYPES.items():
		if not frappe.db.exists("Trade Cost Type", name):
			frappe.get_doc({"doctype": "Trade Cost Type", "cost_name": name, "category": category, "capitalize": cap}).insert(ignore_permissions=True)
	settings = frappe.get_doc("Trade Settings")
	if not settings.default_import_template:
		settings.default_import_template = "Standard Import"
	if not settings.default_export_template:
		settings.default_export_template = "Standard Export"
	settings.seeded = 1
	settings.save(ignore_permissions=True)


STEPS = [ensure_modules, ensure_roles, ensure_custom_fields, seed_defaults]


def after_install():
	for step in STEPS:
		_run(step)
	frappe.clear_cache()


def after_migrate():
	for step in STEPS:
		_run(step)
	frappe.clear_cache()
