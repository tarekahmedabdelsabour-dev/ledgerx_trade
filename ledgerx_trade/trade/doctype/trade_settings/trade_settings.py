import frappe
from frappe import _
from frappe.model.document import Document


class TradeSettings(Document):
	def validate(self):
		for f in ("aci_lead_hours", "aci_warn_hours", "docs_alert_days", "lc_alert_days", "container_alert_days", "lc_presentation_days", "default_free_days"):
			if (self.get(f) or 0) < 0:
				frappe.throw(_("{0} cannot be negative").format(_(self.meta.get_label(f))))
