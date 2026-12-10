"""Links between a shipment and other documents and apps (pure)."""
import re

# documents that get a read-only "Trade Shipment" field so the shipment shows on them too
BACKLINKED = ("Purchase Order", "Purchase Receipt", "Purchase Invoice", "Sales Order", "Delivery Note", "Sales Invoice", "Landed Cost Voucher")


def backlink_changes(old, new):
	"""(to set, to clear) among the (doctype, name) pairs, limited to documents that carry the back-link field."""
	old = {p for p in old or () if p[0] in BACKLINKED}
	new = {p for p in new or () if p[0] in BACKLINKED}
	return sorted(new - old), sorted(old - new)


def in_other_shipment(current_value, this_shipment):
	return bool(current_value) and current_value != this_shipment


def customer_name_from_crm(row):
	org = (row.get("organization") or "").strip()
	if org:
		return org
	name = (row.get("lead_name") or "").strip() or " ".join(p for p in ((row.get("first_name") or "").strip(), (row.get("last_name") or "").strip()) if p)
	return name or None


def raven_channel_name(shipment):
	return re.sub(r"[^a-z0-9_]+", "-", str(shipment).lower()).strip("-")
