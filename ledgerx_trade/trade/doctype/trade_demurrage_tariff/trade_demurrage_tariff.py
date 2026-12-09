import frappe
from frappe import _
from frappe.model.document import Document

from ledgerx_trade.utils.shipment import tier_problems

MESSAGES = {
	"from_day": "A tier must start at day 1 or later",
	"to_before_from": "A tier ends before it starts",
	"negative_rate": "A rate cannot be negative",
	"overlap": "Two tiers cover the same days",
}


class TradeDemurrageTariff(Document):
	def validate(self):
		for p in sorted(set(tier_problems([t.as_dict() for t in self.tiers]))):
			frappe.throw(_(MESSAGES[p]))
