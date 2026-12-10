import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime, getdate, today

from ledgerx_trade.engine.aci import aci_deadline
from ledgerx_trade.engine.demurrage import free_days_end
from ledgerx_trade.engine.documents import missing_required
from ledgerx_trade.utils.links import BACKLINKED, backlink_changes, in_other_shipment
from ledgerx_trade.utils.shipment import LINKABLE, booked_row_problems, container_charge, cost_rows, item_rows, resolve_free_days


class TradeShipment(Document):
	def validate(self):
		self.company_currency = frappe.get_cached_value("Company", self.company, "default_currency")
		if not self.title:
			self.title = self.bl_number or self.name or _("New shipment")
		self._protect_booked_costs()
		self._costs()
		self._items()
		self._documents()
		self._links()
		self._aci()
		self._containers()

	def on_update(self):
		"""Show the shipment on the linked documents (a read-only field), and take it off those that were unlinked."""
		before = self.get_doc_before_save()
		pairs = lambda doc: [(r.reference_doctype, r.reference_name) for r in (doc.links if doc else [])]  # noqa: E731
		to_set, to_clear = backlink_changes(pairs(before), pairs(self))
		self._write_backlinks(to_set, self.name)
		self._write_backlinks(to_clear, None)

	def on_trash(self):
		self._write_backlinks(backlink_changes([(r.reference_doctype, r.reference_name) for r in self.links], [])[1], None)

	def _write_backlinks(self, pairs, value):
		for dt, name in pairs:
			if not frappe.get_meta(dt).has_field("trade_shipment") or not frappe.db.exists(dt, name):
				continue
			current = frappe.db.get_value(dt, name, "trade_shipment")
			if value is None and current != self.name:
				continue  # never clear another shipment's mark
			frappe.db.set_value(dt, name, "trade_shipment", value, update_modified=False)

	def _protect_booked_costs(self):
		"""Booked rows are frozen on the server: a read-only flag is not enforced for API writes."""
		before = self.get_doc_before_save()
		if not before:
			for r in self.costs:
				r.booked_voucher = None
			for c in self.containers:
				c.demurrage_booked = 0
			return
		keys = ("name", "cost_type", "amount", "currency", "exchange_rate", "is_estimate", "booked_voucher")
		problems = booked_row_problems([{k: r.get(k) for k in keys} for r in before.costs], [{k: r.get(k) for k in keys} for r in self.costs])
		if problems:
			frappe.throw(_("A cost that is already booked in a landed cost voucher cannot be changed or deleted here"))
		as_cost = lambda c: {"name": c.name, "booked_voucher": "x" if c.demurrage_booked else "", "amount": c.demurrage_amount, "cost_type": c.container_no}  # noqa: E731
		if booked_row_problems([as_cost(c) for c in before.containers], [as_cost(c) for c in self.containers]):
			frappe.throw(_("A container whose demurrage is already booked cannot be changed or deleted here"))

	def _costs(self):
		categories = {t.name: t.category for t in frappe.get_all("Trade Cost Type", fields=["name", "category"])}
		try:
			res, total = cost_rows([r.as_dict() for r in self.costs], self.company_currency, self.currency, self.exchange_rate, categories)
		except ValueError as e:
			frappe.throw(_("Enter the exchange rate: {0}").format(str(e)))
		for r, v in zip(self.costs, res):
			r.amount_company = v["amount_company"]
			r.currency = r.currency or self.currency
		self.total_costs = total

	def _items(self):
		codes = {r.hs_code for r in self.items if r.hs_code}
		rates = {}
		if codes:
			for h in frappe.get_all("Trade HS Code", filters={"name": ["in", list(codes)]},
			                        fields=["name", "customs_duty_pct", "other_taxes_pct", "review_status"]):
				rates[h.name] = h
		try:
			res, total = item_rows([r.as_dict() for r in self.items], rates, self.company_currency, self.currency, self.exchange_rate)
		except ValueError:
			frappe.throw(_("Enter the exchange rate to estimate the duty"))
		for r, v in zip(self.items, res):
			r.duty_estimate = v["duty_estimate"]
			r.unreviewed = v["unreviewed"]
		self.duty_estimate_total = total

	def _links(self):
		seen = set()
		for r in self.links:
			if r.reference_doctype not in LINKABLE:
				frappe.throw(_("Row {0}: {1} cannot be linked to a shipment").format(r.idx, r.reference_doctype))
			key = (r.reference_doctype, r.reference_name)
			if key in seen:
				frappe.throw(_("Row {0}: {1} {2} is listed twice").format(r.idx, r.reference_doctype, r.reference_name))
			seen.add(key)
			if not frappe.has_permission(r.reference_doctype, "read", r.reference_name):
				frappe.throw(_("Row {0}: you do not have access to {1} {2}").format(r.idx, r.reference_doctype, r.reference_name))
			if r.reference_doctype in BACKLINKED and frappe.get_meta(r.reference_doctype).has_field("trade_shipment"):
				other = frappe.db.get_value(r.reference_doctype, r.reference_name, "trade_shipment")
				if in_other_shipment(other, self.name):
					frappe.throw(_("Row {0}: {1} {2} already belongs to shipment {3}").format(r.idx, r.reference_doctype, r.reference_name, other))

	def _documents(self):
		self.missing_documents = len(missing_required([r.as_dict() for r in self.documents]))

	def _aci(self):
		if self.direction != "Import" or self.aci_status == "Not required" or not self.etd:
			self.aci_deadline = None
			return
		hours = frappe.db.get_single_value("Trade Settings", "aci_lead_hours")
		self.aci_deadline = aci_deadline(get_datetime(self.etd), hours) if hours else None

	def _containers(self):
		settings_free = frappe.db.get_single_value("Trade Settings", "default_free_days")
		for c in self.containers:
			if c.demurrage_booked:
				continue
			tariff = frappe.get_cached_doc("Trade Demurrage Tariff", c.demurrage_tariff) if c.demurrage_tariff else None
			if tariff and tariff.currency != self.currency:
				frappe.throw(_("Container {0}: the tariff is in {1} but the shipment is in {2}").format(c.container_no, tariff.currency, self.currency))
			free = resolve_free_days(c.free_days, tariff.default_free_days if tariff else None, settings_free)
			c.free_days = free or 0
			c.free_days_end, c.demurrage_days, c.demurrage_amount = None, 0, 0
			if not c.discharge_date or free is None:
				continue  # free days unknown: nothing is worked out or reminded
			c.free_days_end = free_days_end(getdate(c.discharge_date), free)
			end = getdate(c.empty_return_date or c.gate_out_date or today())
			res = container_charge(getdate(c.discharge_date), end, free, [t.as_dict() for t in tariff.tiers] if tariff else [], c.size)
			c.demurrage_days, c.demurrage_amount = res["days"], res["amount"]
			if res["uncovered"]:
				frappe.msgprint(_("Container {0}: {1} days are not covered by any tariff tier and are not charged").format(c.container_no, res["uncovered"]), indicator="orange")
