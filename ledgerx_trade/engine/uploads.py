"""Safe intake of uploaded files into a shipment (pure)."""
MAX_BATCH = 500


def clean_urls(urls):
	out = []
	for u in urls or ():
		u = (u or "").strip()
		if u and u not in out:
			out.append(u)
	return out


def file_is_takeable(file_row, user):
	"""Only a private file the user uploaded and nothing else holds may be filed into a shipment."""
	return file_row.get("owner") == user and not file_row.get("attached_to_doctype") and bool(file_row.get("is_private"))
