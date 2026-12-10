import json

import frappe
from frappe import _
from frappe.utils import flt, today

from ledgerx_trade.engine.documents import merge_template
from ledgerx_trade.engine.uploads import MAX_BATCH, clean_urls, file_is_takeable
from ledgerx_trade.utils.links import customer_name_from_crm, raven_channel_name
from ledgerx_trade.utils.shipment import can_review, container_charge, resolve_free_days, split_bookable

MONEY_ROLES = ("Trade Admin", "Trade Manager", "Trade Accountant", "System Manager")
REVIEW_ROLES = ("Trade Admin", "Trade Customs Reviewer", "System Manager")


def _need_role(roles):
	if frappe.session.user != "Administrator" and not set(frappe.get_roles()) & set(roles):
		frappe.throw(_("You do not have permission for this action"), frappe.PermissionError)


def _lock(shipment):
	"""Take the shipment's row lock so two people cannot do the same money step at once, then load the fresh document."""
	frappe.has_permission("Trade Shipment", "write", shipment, throw=True)
	frappe.db.get_value("Trade Shipment", shipment, "name", for_update=True)
	return frappe.get_doc("Trade Shipment", shipment)


@frappe.whitelist(methods=["POST"])
def apply_template(shipment, template=None):
	"""Add the documents of a template to the shipment's checklist; documents already there are left alone."""
	doc = _lock(shipment)
	if not template:
		field = "default_import_template" if doc.direction == "Import" else "default_export_template"
		template = frappe.db.get_single_value("Trade Settings", field)
	if not template:
		frappe.throw(_("Choose a template, or set a default one in Trade Settings"))
	t = frappe.get_doc("Trade Document Template", template)
	if t.direction != doc.direction:
		frappe.throw(_("This template is for {0} shipments").format(_(t.direction)))
	new = merge_template([r.document_type for r in doc.documents], [r.as_dict() for r in t.items])
	for r in new:
		doc.append("documents", r)
	doc.save()
	return {"added": len(new)}


@frappe.whitelist(methods=["POST"])
def add_shipment_documents(shipment, file_urls, document_type):
	"""File many uploaded scans into the checklist at once. Only private files the user just uploaded can be taken."""
	if isinstance(file_urls, str):
		file_urls = json.loads(file_urls)
	urls = clean_urls(file_urls)
	if not urls:
		frappe.throw(_("No files were sent"))
	if len(urls) > MAX_BATCH:
		frappe.throw(_("Send at most {0} files at a time").format(MAX_BATCH))
	if not frappe.db.exists("Trade Document Type", document_type):
		frappe.throw(_("Choose the document type"))
	doc = _lock(shipment)
	taken = []
	for url in urls:
		row = frappe.db.get_value("File", {"file_url": url}, ["name", "file_name", "owner", "attached_to_doctype", "is_private"], as_dict=True)
		if not row or not file_is_takeable(row, frappe.session.user):
			frappe.throw(_("The file {0} cannot be added to a shipment").format(frappe.bold(url)))
		taken.append(row)
		doc.append("documents", {"document_type": document_type, "status": "Received", "file": url, "note": (row.file_name or "")[:140]})
	doc.save()
	for row in taken:
		frappe.db.set_value("File", row.name, {"attached_to_doctype": "Trade Shipment", "attached_to_name": shipment}, update_modified=False)
	return {"added": len(taken)}


@frappe.whitelist(methods=["POST"])
def add_duty_estimate(shipment):
	"""Put the estimated duty on the cost list as an estimate line (replaced each time, never doubled)."""
	_need_role(MONEY_ROLES)
	doc = _lock(shipment)
	cost_type = frappe.db.get_value("Trade Cost Type", {"category": "Customs Duty"}, "name")
	if not cost_type:
		frappe.throw(_("Create a cost type with the category Customs Duty first"))
	for r in list(doc.costs):
		if r.is_estimate and r.cost_type == cost_type and not r.booked_voucher:  # found by what it is, never by its text (which is translated)
			doc.remove(r)
	if flt(doc.duty_estimate_total):
		doc.append("costs", {"cost_type": cost_type, "description": _("Estimated duty"), "currency": frappe.get_cached_value("Company", doc.company, "default_currency"),
		                     "amount": doc.duty_estimate_total, "is_estimate": 1})
	doc.save()
	return {"estimate": doc.duty_estimate_total, "unreviewed": sum(1 for r in doc.items if r.unreviewed)}


@frappe.whitelist(methods=["POST"])
def book_landed_cost(shipment):
	"""Draft ONE Landed Cost Voucher for the capitalised, unbooked, non-estimate costs and mark them booked.

	The voucher stays a draft: the accountant reviews it and submits it in ERPNext."""
	_need_role(MONEY_ROLES)
	doc = _lock(shipment)
	if doc.direction != "Import":
		frappe.throw(_("A landed cost voucher is for imports only"))
	frappe.has_permission("Landed Cost Voucher", "create", throw=True)
	receipts = [r.reference_name for r in doc.links if r.reference_doctype == "Purchase Receipt"
	            and frappe.db.get_value("Purchase Receipt", r.reference_name, "docstatus") == 1]
	if not receipts:
		frappe.throw(_("Link a submitted Purchase Receipt to this shipment first"))
	for name in receipts:
		if frappe.db.get_value("Purchase Receipt", name, "company") != doc.company:
			frappe.throw(_("Purchase Receipt {0} belongs to another company").format(name))
	types = {t.name: t for t in frappe.get_all("Trade Cost Type", fields=["name", "capitalize", "expense_account"])}
	book, no_account = split_bookable([r.as_dict() for r in doc.costs], types)
	if no_account:
		frappe.throw(_("Set an expense account on the cost type of row {0}").format(", ".join(str(r["idx"]) for r in no_account)))
	if not book:
		frappe.throw(_("There are no costs left to book"))
	company_currency = frappe.get_cached_value("Company", doc.company, "default_currency")
	for r in book:
		acc = frappe.db.get_value("Account", types[r["cost_type"]].expense_account, ["company", "account_currency"], as_dict=True)
		if not acc or acc.company != doc.company or acc.account_currency not in (None, "", company_currency):
			frappe.throw(_("The expense account of cost type {0} must belong to {1} and be in {2}").format(r["cost_type"], doc.company, company_currency))
	lcv = frappe.new_doc("Landed Cost Voucher")
	lcv.company = doc.company
	lcv.posting_date = today()
	lcv.distribute_charges_based_on = "Amount"
	for name in receipts:
		lcv.append("purchase_receipts", {"receipt_document_type": "Purchase Receipt", "receipt_document": name})
	lcv.get_items_from_purchase_receipts()
	for r in book:
		lcv.append("taxes", {"description": r.get("description") or r["cost_type"], "expense_account": types[r["cost_type"]].expense_account,
		                     "amount": r["amount_company"], "exchange_rate": 1})
	if frappe.get_meta("Landed Cost Voucher").has_field("trade_shipment"):
		lcv.trade_shipment = doc.name
	lcv.insert()
	doc.append("links", {"reference_doctype": "Landed Cost Voucher", "reference_name": lcv.name})
	for r in doc.costs:
		if r.name in {b["name"] for b in book}:
			r.booked_voucher = lcv.name
	doc.save()
	return {"voucher": lcv.name, "booked": len(book)}


@frappe.whitelist(methods=["POST"])
def unbook_landed_cost(shipment, voucher):
	"""Release the costs booked into a voucher that is still a draft or was cancelled, so they can be booked again."""
	_need_role(("Trade Admin", "Trade Accountant", "System Manager"))
	doc = _lock(shipment)
	status = frappe.db.get_value("Landed Cost Voucher", voucher, "docstatus")
	if status == 1:
		frappe.throw(_("Voucher {0} is submitted: cancel it in ERPNext first").format(voucher))
	rows = [r for r in doc.costs if r.booked_voucher == voucher]
	if not rows:
		frappe.throw(_("No cost of this shipment is booked in {0}").format(voucher))
	for r in rows:
		frappe.db.set_value("Trade Shipment Cost", r.name, "booked_voucher", None)
	frappe.get_doc("Trade Shipment", shipment).add_comment("Info", _("Costs released from voucher {0}").format(voucher))
	return {"released": len(rows)}


@frappe.whitelist(methods=["POST"])
def book_demurrage(shipment, container):
	"""Turn a finished container's waiting charge into a cost line (once)."""
	_need_role(MONEY_ROLES)
	doc = _lock(shipment)
	row = next((c for c in doc.containers if c.name == container), None)
	if not row:
		frappe.throw(_("Container not found on this shipment"))
	if row.demurrage_booked:
		frappe.throw(_("Demurrage for container {0} is already booked").format(row.container_no))
	if not (row.empty_return_date or row.gate_out_date):
		frappe.throw(_("Enter the gate-out or empty return date before booking"))
	tariff = frappe.get_doc("Trade Demurrage Tariff", row.demurrage_tariff) if row.demurrage_tariff else None
	free = resolve_free_days(row.free_days, tariff.default_free_days if tariff else None, frappe.db.get_single_value("Trade Settings", "default_free_days"))
	if free is None or not row.discharge_date or not tariff:
		frappe.throw(_("Container {0} needs a discharge date, free days and a tariff before booking").format(row.container_no))
	end = frappe.utils.getdate(row.empty_return_date or row.gate_out_date)
	res = container_charge(frappe.utils.getdate(row.discharge_date), end, free, [t.as_dict() for t in tariff.tiers], row.size)
	if res["uncovered"]:
		frappe.throw(_("Container {0}: {1} days are not covered by any tariff tier. Complete the tariff first").format(row.container_no, res["uncovered"]))
	if not flt(res["amount"]):
		frappe.throw(_("There is no demurrage to book for container {0}").format(row.container_no))
	cost_type = frappe.db.get_value("Trade Cost Type", {"category": "Demurrage"}, "name")
	if not cost_type:
		frappe.throw(_("Create a cost type with the category Demurrage first"))
	doc.append("costs", {"cost_type": cost_type, "description": _("Demurrage {0}").format(row.container_no), "currency": doc.currency, "amount": res["amount"]})
	row.demurrage_booked = 1
	row.demurrage_amount = res["amount"]
	row.demurrage_days = res["days"]
	doc.save()
	return {"amount": res["amount"]}


@frappe.whitelist(methods=["POST"])
def mark_hs_reviewed(hs_code):
	"""A customs reviewer confirms the rates were checked against the tariff."""
	_need_role(REVIEW_ROLES)
	frappe.has_permission("Trade HS Code", "write", hs_code, throw=True)
	row = frappe.db.get_value("Trade HS Code", hs_code, ["customs_duty_pct", "other_taxes_pct", "duty_free", "review_status"], as_dict=True, for_update=True)
	if not row:
		frappe.throw(_("HS code not found"))
	if not can_review(row.customs_duty_pct, row.other_taxes_pct, row.duty_free):
		frappe.throw(_("Enter the duty rate from the tariff, or tick Duty Free if the tariff says 0%, before reviewing"))
	if row.review_status == "Reviewed":
		frappe.throw(_("This rate is already reviewed"))
	frappe.db.set_value("Trade HS Code", hs_code, {"review_status": "Reviewed", "reviewed_by": frappe.session.user, "reviewed_on": frappe.utils.now_datetime()})
	return {"ok": 1}


@frappe.whitelist()
def shipment_profit(shipment):
	"""Sales - goods - all costs, in company currency, from the submitted invoices linked to the shipment."""
	from ledgerx_trade.utils.report import profit_rows

	frappe.has_permission("Trade Shipment", "read", shipment, throw=True)
	doc = frappe.get_doc("Trade Shipment", shipment)
	inv, hidden = {}, 0
	for r in doc.links:
		if r.reference_doctype not in ("Sales Invoice", "Purchase Invoice"):
			continue
		if not frappe.has_permission(r.reference_doctype, "read", r.reference_name):
			hidden += 1
			continue
		v = frappe.db.get_value(r.reference_doctype, r.reference_name, ["base_net_total", "docstatus"], as_dict=True)
		if v and v.docstatus == 1:
			inv[(r.reference_doctype, r.reference_name)] = flt(v.base_net_total)
	links = [(doc.name, r.reference_doctype, r.reference_name) for r in doc.links]
	out = profit_rows([{"name": doc.name, "total_costs": doc.total_costs}], links, inv)[0]
	out["hidden_invoices"] = hidden
	out["currency"] = frappe.get_cached_value("Company", doc.company, "default_currency")
	return out


@frappe.whitelist(methods=["POST"])
def create_shipment_from_crm(deal, direction="Export"):
	"""Turn a CRM deal into a draft shipment for its customer (created once if it does not exist yet)."""
	if "crm" not in frappe.get_installed_apps() or not frappe.db.exists("DocType", "CRM Deal"):
		frappe.throw(_("Frappe CRM is not installed"))
	if direction not in ("Import", "Export"):
		frappe.throw(_("Choose Import or Export"))
	frappe.has_permission("CRM Deal", "read", deal, throw=True)
	frappe.has_permission("Trade Shipment", "create", throw=True)
	row = frappe.db.get_value("CRM Deal", deal, ["organization", "lead_name", "first_name", "last_name"], as_dict=True) or {}
	name = customer_name_from_crm(row)
	if not name:
		frappe.throw(_("The CRM deal has no organization or contact name to create a customer from"))
	existing = frappe.db.get_value("Trade Shipment", {"crm_deal": deal}) if frappe.get_meta("Trade Shipment").has_field("crm_deal") else None
	if existing:
		return {"shipment": existing, "created": 0}
	company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value("Trade Settings", "company")
	if not company:
		frappe.throw(_("Set the company in Trade Settings first"))
	customer = frappe.db.get_value("Customer", {"customer_name": name})
	if not customer:
		frappe.has_permission("Customer", "create", throw=True)
		customer = frappe.get_doc({"doctype": "Customer", "customer_name": name, "customer_type": "Company"}).insert().name
	values = {"doctype": "Trade Shipment", "direction": direction, "company": company, "customer": customer, "title": name,
	          "currency": frappe.get_cached_value("Company", company, "default_currency")}
	if frappe.get_meta("Trade Shipment").has_field("crm_deal"):
		values["crm_deal"] = deal
	return {"shipment": frappe.get_doc(values).insert().name, "created": 1}


@frappe.whitelist(methods=["POST"])
def open_shipment_chat(shipment):
	"""Open (creating once) a private Raven room for the shipment; only people who can open the shipment are added."""
	if "raven" not in frappe.get_installed_apps():
		frappe.throw(_("Raven is not installed"))
	frappe.has_permission("Trade Shipment", "read", shipment, throw=True)
	doc = frappe.get_doc("Trade Shipment", shipment)
	channel = frappe.db.get_value("Raven Channel", {"linked_doctype": "Trade Shipment", "linked_document": shipment})
	if not channel:
		workspace = frappe.db.get_value("Raven Workspace", {}, "name") if frappe.db.exists("DocType", "Raven Workspace") else None
		ch = frappe.get_doc({"doctype": "Raven Channel", "channel_name": raven_channel_name(shipment), "type": "Private", "channel_description": doc.title,
		                     "linked_doctype": "Trade Shipment", "linked_document": shipment, "workspace": workspace})
		ch.insert(ignore_permissions=True)
		channel = ch.name
	for user in {doc.responsible, doc.owner, frappe.session.user} - {None}:
		if not frappe.db.get_value("User", user, "enabled") or not frappe.has_permission("Trade Shipment", "read", shipment, user=user):
			continue
		if not frappe.db.exists("Raven Channel Member", {"channel_id": channel, "user_id": user}):
			frappe.get_doc({"doctype": "Raven Channel Member", "channel_id": channel, "user_id": user}).insert(ignore_permissions=True)
	return {"channel": channel, "workspace": frappe.db.get_value("Raven Channel", channel, "workspace")}
