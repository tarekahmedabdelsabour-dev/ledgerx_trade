"""Which scanned codes may belong to a shipment (pure: no frappe)."""
import re

_NAME = re.compile(r"^TSH-\d{4}-\d{5}$")
_REF = re.compile(r"^[A-Za-z0-9._/-]{3,60}$")


def parse(code):
	"""("name", shipment) for a shipment name, ("ref", text) for a container / B-L / declaration number to look up, else None."""
	text = code.strip() if isinstance(code, str) else ""
	if _NAME.match(text.upper()):
		return ("name", text.upper())
	if _REF.match(text):
		return ("ref", text)
	return None
