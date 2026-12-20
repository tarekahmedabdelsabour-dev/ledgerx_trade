from ledgerx_trade.engine.scan_codes import parse


def test_shipment_name():
	assert parse("TSH-2026-00001") == ("name", "TSH-2026-00001")
	assert parse(" tsh-2026-00012 ") == ("name", "TSH-2026-00012")


def test_other_text_is_a_reference_to_look_up():
	assert parse("MSCU1234567") == ("ref", "MSCU1234567")
	assert parse("  BL-778/22 ") == ("ref", "BL-778/22")


def test_junk_and_overlong_codes_are_not_ours():
	for code in ("", None, "   ", "x" * 61, "a b c"):
		assert parse(code) is None
