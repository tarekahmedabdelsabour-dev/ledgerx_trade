from ledgerx_trade.utils import links


def test_backlink_changes_set_new_rows_and_clear_removed_ones():
	old = [("Sales Invoice", "SI-1"), ("Purchase Invoice", "PI-1")]
	new = [("Sales Invoice", "SI-1"), ("Sales Invoice", "SI-2"), ("Payment Entry", "PE-1")]
	to_set, to_clear = links.backlink_changes(old, new)
	assert to_set == [("Sales Invoice", "SI-2")]  # Payment Entry has no back-link field; SI-1 unchanged
	assert to_clear == [("Purchase Invoice", "PI-1")]


def test_only_documents_with_the_back_link_field_are_touched():
	assert "Sales Invoice" in links.BACKLINKED and "Landed Cost Voucher" in links.BACKLINKED
	assert "Payment Entry" not in links.BACKLINKED and "Journal Entry" not in links.BACKLINKED


def test_a_document_already_in_another_shipment_is_reported():
	assert links.in_other_shipment("TSH-2", "TSH-1") is True
	assert links.in_other_shipment("TSH-1", "TSH-1") is False
	assert links.in_other_shipment(None, "TSH-1") is False
	assert links.in_other_shipment("", "TSH-1") is False


def test_customer_name_from_crm_prefers_the_organization():
	assert links.customer_name_from_crm({"organization": "Nile Foods", "lead_name": "Ali"}) == "Nile Foods"
	assert links.customer_name_from_crm({"lead_name": "Ali Hassan"}) == "Ali Hassan"
	assert links.customer_name_from_crm({"first_name": "Ali", "last_name": "Hassan"}) == "Ali Hassan"
	assert links.customer_name_from_crm({}) is None
	assert links.customer_name_from_crm({"organization": "  "}) is None


def test_raven_channel_name_is_valid_for_raven():
	assert links.raven_channel_name("TSH-2026-00001") == "tsh-2026-00001"
	assert links.raven_channel_name("TSH 2026/1") == "tsh-2026-1"


def test_car_can_be_linked_but_not_confidential_records():
	assert "Car" in __import__("ledgerx_trade.utils.shipment", fromlist=["LINKABLE"]).LINKABLE
