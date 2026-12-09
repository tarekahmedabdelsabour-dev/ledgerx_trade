import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from ledgerx_trade.engine.lc import lc_problems, presentation_deadline
from ledgerx_trade.utils.shipment import lc_figures

PROBLEMS = {
	"amount_missing": "Enter the credit amount",
	"expiry_before_issue": "The expiry date is before the issue date",
	"latest_shipment_after_expiry": "The latest shipment date is after the expiry date",
	"over_utilised": "The shipments use more than the credit allows (amount plus tolerance)",
}


class TradeLetterofCredit(Document):
	def validate(self):
		days = self.presentation_days or frappe.db.get_single_value("Trade Settings", "lc_presentation_days")
		seen = set()
		for r in self.shipments:
			if r.shipment in seen:
				frappe.throw(_("Shipment {0} is listed twice").format(r.shipment))
			seen.add(r.shipment)
			r.presentation_deadline = presentation_deadline(getdate(r.shipment_date) if r.shipment_date else None, days,
			                                                getdate(self.expiry_date) if self.expiry_date else None)
		f = lc_figures(self.amount, self.tolerance_pct, self.margin_pct, [r.as_dict() for r in self.shipments])
		self.utilised, self.available, self.margin_amount = f["utilised"], f["available"], f["margin_amount"]
		d = {k: getattr(self, k) for k in ("amount", "tolerance_pct", "utilised", "issue_date", "expiry_date", "latest_shipment_date")}
		d = {k: (getdate(v) if k.endswith("_date") and v else v) for k, v in d.items()}
		for p in lc_problems(d):
			frappe.throw(_(PROBLEMS[p]))
