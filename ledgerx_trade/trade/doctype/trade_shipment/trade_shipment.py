import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime, getdate, today

from ledgerx_trade.engine.aci import aci_deadline
from ledgerx_trade.engine.demurrage import demurrage, free_days_end
from ledgerx_trade.engine.documents import missing_required
from ledgerx_trade.utils.shipment import LINKABLE, cost_rows, item_rows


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

	def _protect_booked_costs(self):
		before = self.get_doc_before_save()
		if not before:
			return
		old = {r.name: r for r in before.costs}
		for r in self.costs:
			o = old.get(r.name)
			if o and o.booked_voucher and (o.amount != r.amount or o.currency != r.currency or o.cost_type != r.cost_type):
				frappe.throw(_("Cost row {0} is already booked in {1} and cannot be changed").format(r.idx, o.booked_voucher))
		kept = {r.name for r in self.costs}
		for n, o in old.items():
			if o.booked_voucher and n not in kept:
				frappe.throw(_("Cost row {0} is already booked in {1} and cannot be deleted").format(o.idx, o.booked_voucher))

	def _costs(self):
		try:
			res, total = cost_rows([r.as_dict() for r in self.costs], self.company_currency, self.currency, self.exchange_rate)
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

	def _documents(self):
		self.missing_documents = len(missing_required([r.as_dict() for r in self.documents]))

	def _aci(self):
		if self.direction != "Import" or self.aci_status == "Not required" or not self.etd:
			self.aci_deadline = None
			return
		hours = frappe.db.get_single_value("Trade Settings", "aci_lead_hours")
		self.aci_deadline = aci_deadline(get_datetime(self.etd), hours) if hours else None

	def _containers(self):
		settings_free = frappe.db.get_single_value("Trade Settings", "default_free_days") or 0
		for c in self.containers:
			if c.demurrage_booked:
				continue
			tariff = frappe.get_cached_doc("Trade Demurrage Tariff", c.demurrage_tariff) if c.demurrage_tariff else None
			if tariff and tariff.currency != self.currency:
				frappe.throw(_("Container {0}: the tariff is in {1} but the shipment is in {2}").format(c.container_no, tariff.currency, self.currency))
			free = c.free_days if c.free_days not in (None, "") else (tariff.default_free_days if tariff and tariff.default_free_days else settings_free)
			c.free_days = free
			if not c.discharge_date:
				c.free_days_end = None
				c.demurrage_days, c.demurrage_amount = 0, 0
				continue
			c.free_days_end = free_days_end(getdate(c.discharge_date), free)
			end = getdate(c.empty_return_date or c.gate_out_date or today())
			res = demurrage(getdate(c.discharge_date), end, free, [t.as_dict() for t in tariff.tiers] if tariff else [])
			c.demurrage_days, c.demurrage_amount = res["days"], res["amount"]
