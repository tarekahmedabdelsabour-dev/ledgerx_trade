"""Document checklist rules (pure)."""

PRESENT = ("Received", "Verified")


def merge_template(existing_types, template_rows):
	"""Rows to add so every template document is on the shipment; documents already there are left alone."""
	have = set(existing_types or ())
	out = []
	for r in template_rows or ():
		t = r.get("document_type")
		if t and t not in have:
			have.add(t)
			out.append({"document_type": t, "required": 1 if r.get("required") else 0, "status": "Missing"})
	return out


def missing_required(rows):
	return [r["document_type"] for r in rows or () if r.get("required") and r.get("status") == "Missing"]


def unverified(rows):
	return [r["document_type"] for r in rows or () if r.get("required") and r.get("status") == "Received"]
