"""Row building for the profitability report (pure)."""
from ledgerx_trade.engine.costs import profit


def profit_rows(shipments, links, invoice_values):
	"""links: (shipment, doctype, name); invoice_values: {(doctype, name): base net total}, only invoices the user may see and that are submitted."""
	by_ship = {}
	for ship, dt, name in links:
		by_ship.setdefault(ship, []).append((dt, name))
	out = []
	for s in shipments:
		revenue = goods = 0.0
		has_sales = False
		for dt, name in by_ship.get(s["name"], ()):
			v = invoice_values.get((dt, name))
			if v is None:
				continue
			if dt == "Sales Invoice":
				revenue += v
				has_sales = True
			elif dt == "Purchase Invoice":
				goods += v
		row = profit(revenue, goods, s.get("total_costs"))
		row.update({"name": s["name"], "no_sales_invoice": not has_sales})
		out.append(row)
	return out
