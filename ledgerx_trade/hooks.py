from ledgerx_trade import __version__ as app_version  # noqa: F401

app_name = "ledgerx_trade"
app_title = "LedgerX Trade"
app_publisher = "LedgerX"
app_description = "Import and export for LedgerX: shipment files, documents, costs and profit, letters of credit, HS codes, containers and demurrage"
app_email = "hello@ledgerx.local"
app_license = "mit"

required_apps = ["erpnext"]

add_to_apps_screen = [
	{
		"name": "ledgerx_trade",
		"logo": "/assets/ledgerx/images/apps/trade.svg",
		"title": "Import & Export",
		"route": "/desk/trade",
		"has_permission": "ledgerx_trade.install.check_app_permission",
	}
]

after_install = "ledgerx_trade.install.after_install"
after_migrate = "ledgerx_trade.install.after_migrate"

scheduler_events = {"daily": ["ledgerx_trade.tasks.daily"]}
app_include_icons = ["/assets/ledgerx_trade/icons/module-icons.svg"]
ledgerx_scan_handlers = ["ledgerx_trade.scan.handle"]
