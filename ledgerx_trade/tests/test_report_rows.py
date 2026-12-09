from ledgerx_trade.utils.report import profit_rows


def test_profit_rows_sum_each_shipments_own_invoices_only():
	ships = [{"name": "S1", "total_costs": 100}, {"name": "S2", "total_costs": 0}]
	links = [("S1", "Sales Invoice", "SI-1"), ("S1", "Purchase Invoice", "PI-1"), ("S2", "Sales Invoice", "SI-2"), ("S2", "Sales Invoice", "SI-9")]
	inv = {("Sales Invoice", "SI-1"): 1000, ("Purchase Invoice", "PI-1"): 600, ("Sales Invoice", "SI-2"): 50}
	rows = {r["name"]: r for r in profit_rows(ships, links, inv)}
	assert rows["S1"]["profit"] == 300 and rows["S1"]["margin_pct"] == 30
	assert rows["S2"]["revenue"] == 50 and rows["S2"]["margin_pct"] == 100  # SI-9 is not visible/submitted, so it adds nothing


def test_shipment_without_sales_invoice_is_flagged_not_shown_as_zero_margin_profit():
	rows = profit_rows([{"name": "S1", "total_costs": 40}], [("S1", "Purchase Invoice", "PI-1")], {("Purchase Invoice", "PI-1"): 500})
	assert rows[0]["no_sales_invoice"] and rows[0]["profit"] == -540 and rows[0]["margin_pct"] is None
