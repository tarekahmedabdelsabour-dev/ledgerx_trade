import frappe
from frappe import _
from frappe.model.document import Document


class TradeHSCode(Document):
	def validate(self):
		for f in ("customs_duty_pct", "other_taxes_pct"):
			v = self.get(f)
			if v is not None and not 0 <= float(v) <= 100:
				frappe.throw(_("A rate must be between 0 and 100"))
		if self.duty_free and (self.customs_duty_pct or self.other_taxes_pct):
			frappe.throw(_("A duty free code cannot have a rate"))
		before = self.get_doc_before_save()
		changed = before and any((before.get(f) or 0) != (self.get(f) or 0) for f in ("customs_duty_pct", "other_taxes_pct", "effective_from", "duty_free"))
		if self.is_new() or changed:
			# a new or changed rate is not trusted until a customs reviewer has checked it against the tariff
			self.review_status, self.reviewed_by, self.reviewed_on = "Not reviewed", None, None
