"""Field specs for every Trade DocType. See gen.py."""


def F(fieldname, ftype, label, **o):
	return ("F", fieldname, ftype, label, o)


def S(label="", **o):
	return ("S", label, o)


def C(**o):
	return ("C", o)


DOCTYPES = []
EXTRA_STRINGS = []

DIRECTIONS = "Import\nExport"
SIZES = "20GP\n40GP\n40HC\n20RF\n40RF\nOther"
SHIPMENT_STATUS = "Draft\nBooked\nIn Transit\nArrived\nCustoms Clearance\nCleared\nDelivered\nClosed\nCancelled"
STEP_STATUS = "Not required\nNot started\nSubmitted\nAccepted\nRejected"
COST_CATEGORIES = ("Freight\nCustoms Duty\nClearance\nInsurance\nPort and Terminal\nInland Transport\nDemurrage\n"
                   "Bank Charges\nExchange Difference\nOther")
BY_HAND = "Entered by hand. LedgerX does not connect to Nafeza, ACI or UCR."

# --------------------------------------------------------------------------- master data
DOCTYPES.append(dict(
	name="Trade Document Type", autoname="field:document_name", title_field="document_name", icon="fa fa-file-text-o",
	search_fields="document_name,applies_to", perms="master",
	fields=[
		F("document_name", "Data", "Document Name", reqd=1, unique=1, in_list_view=1),
		F("applies_to", "Select", "Applies To", default="Both", in_list_view=1, options="Both\nImport\nExport"),
		F("description", "Small Text", "Description"),
	],
))

DOCTYPES.append(dict(
	name="Trade Document Template Item", istable=True,
	fields=[
		F("document_type", "Link", "Document", options="Trade Document Type", reqd=1, in_list_view=1),
		F("required", "Check", "Required", default="1", in_list_view=1),
		F("note", "Data", "Note", in_list_view=1),
	],
))

DOCTYPES.append(dict(
	name="Trade Document Template", autoname="field:template_name", title_field="template_name", icon="fa fa-list-alt",
	search_fields="template_name,direction", perms="master",
	fields=[
		F("template_name", "Data", "Template Name", reqd=1, unique=1, in_list_view=1),
		F("direction", "Select", "Direction", reqd=1, in_list_view=1, options=DIRECTIONS),
		F("items", "Table", "Documents", options="Trade Document Template Item",
			description="The documents every shipment of this kind should have. Adjust them to what your customs broker and bank ask for."),
	],
))

DOCTYPES.append(dict(
	name="Trade Cost Type", autoname="field:cost_name", title_field="cost_name", icon="fa fa-money",
	search_fields="cost_name,category", perms="master",
	fields=[
		F("cost_name", "Data", "Cost Name", reqd=1, unique=1, in_list_view=1),
		F("category", "Select", "Category", reqd=1, in_list_view=1, options=COST_CATEGORIES),
		F("capitalize", "Check", "Add to Item Cost", in_list_view=1,
			description="Imports only: the cost is spread over the received items through a Landed Cost Voucher."),
		F("expense_account", "Link", "Expense Account", options="Account", depends_on="capitalize",
			description="The account the Landed Cost Voucher credits. Required to book this cost."),
		F("description", "Small Text", "Description"),
	],
))

DOCTYPES.append(dict(
	name="Trade Demurrage Tier", istable=True,
	fields=[
		F("size_group", "Select", "Container Size", default="Any", in_list_view=1, options="Any\n20ft\n40ft"),
		F("from_day", "Int", "From Day", reqd=1, in_list_view=1),
		F("to_day", "Int", "To Day", in_list_view=1, description="0 = until the container is collected."),
		F("rate", "Currency", "Rate Per Day", reqd=1, in_list_view=1, options="currency"),
	],
))

DOCTYPES.append(dict(
	name="Trade Demurrage Tariff", autoname="field:tariff_name", title_field="tariff_name", icon="fa fa-clock-o",
	search_fields="tariff_name,shipping_line", perms="master",
	fields=[
		F("tariff_name", "Data", "Tariff Name", reqd=1, unique=1, in_list_view=1),
		F("shipping_line", "Data", "Shipping Line", in_list_view=1),
		F("currency", "Link", "Currency", options="Currency", reqd=1),
		F("default_free_days", "Int", "Free Days", description="Days after discharge before charges start. Copy from the shipping line's tariff."),
		F("tiers", "Table", "Daily Rates", options="Trade Demurrage Tier",
			description="Day 1 is the first chargeable day after the free days. Copy the rates from the shipping line's published tariff."),
	],
))

DOCTYPES.append(dict(
	name="Trade HS Code", autoname="field:hs_code", title_field="hs_code", icon="fa fa-barcode", perms="tariff",
	search_fields="hs_code,description",
	fields=[
		F("hs_code", "Data", "HS Code", reqd=1, unique=1, in_list_view=1),
		F("description", "Small Text", "Description", in_list_view=1),
		S("Rates"),
		F("customs_duty_pct", "Percent", "Customs Duty %", in_list_view=1,
			description="Copy from the customs tariff. LedgerX has no built-in rates."),
		F("other_taxes_pct", "Percent", "Other Duties and Taxes %",
			description="Any further percentage charged on the value, if you want it in the estimate."),
		F("duty_free", "Check", "Duty Free", description="Tick only if the tariff really says 0%. A code with no rate and not ticked cannot be reviewed."),
		F("effective_from", "Date", "Effective From"),
		S("Review"),
		F("review_status", "Select", "Review Status", default="Not reviewed", read_only=1, in_list_view=1, in_standard_filter=1,
			options="Not reviewed\nReviewed"),
		F("reviewed_by", "Link", "Reviewed By", options="User", read_only=1),
		F("reviewed_on", "Datetime", "Reviewed On", read_only=1),
		F("notes", "Small Text", "Notes"),
	],
))

DOCTYPES.append(dict(
	name="Trade Settings", single=True, perms="settings", icon="fa fa-cog",
	fields=[
		F("company", "Link", "Company", options="Company"),
		S("Registration (ACI)"),
		F("aci_lead_hours", "Int", "Start Registration This Many Hours Before Departure", default="8",
			description="Default only. Check the current rule with your customs broker and change it here."),
		F("aci_warn_hours", "Int", "Warn This Many Hours Before the Deadline", default="24"),
		S("Reminders"),
		F("reminders_enabled", "Check", "Daily Reminders", default="1"),
		F("docs_alert_days", "Int", "Warn About Missing Documents This Many Days Before Arrival", default="5"),
		F("lc_alert_days", "Int", "Warn About Letters of Credit This Many Days Before a Date", default="7"),
		F("container_alert_days", "Int", "Warn About Containers This Many Days Before Free Days End", default="2"),
		S("Defaults"),
		F("lc_presentation_days", "Int", "Days to Present Documents After Shipment", default="21",
			description="Default only. The credit's own terms decide: write them on each letter of credit."),
		F("default_import_template", "Link", "Import Documents Template", options="Trade Document Template"),
		F("default_export_template", "Link", "Export Documents Template", options="Trade Document Template"),
		F("default_free_days", "Int", "Container Free Days", description="Used only when neither the container nor its tariff gives free days. Empty = unknown: no free-days date is worked out."),
		F("seeded", "Check", "Seeded", hidden=1, read_only=1, no_copy=1),
	],
))

# --------------------------------------------------------------------------- shipment tables
DOCTYPES.append(dict(
	name="Trade Shipment Document", istable=True,
	fields=[
		F("document_type", "Link", "Document", options="Trade Document Type", reqd=1, in_list_view=1),
		F("required", "Check", "Required", default="1", in_list_view=1),
		F("status", "Select", "Status", default="Missing", in_list_view=1, options="Missing\nReceived\nVerified\nNot applicable"),
		F("document_no", "Data", "Document No."),
		F("document_date", "Date", "Document Date"),
		F("file", "Attach", "File", in_list_view=1),
		F("note", "Data", "Note"),
	],
))

DOCTYPES.append(dict(
	name="Trade Shipment Cost", istable=True,
	fields=[
		F("cost_type", "Link", "Cost", options="Trade Cost Type", reqd=1, in_list_view=1),
		F("description", "Data", "Description", in_list_view=1),
		F("currency", "Link", "Currency", options="Currency", reqd=1),
		F("amount", "Currency", "Amount", reqd=1, in_list_view=1, options="currency",
			description="Negative for a favourable difference."),
		F("exchange_rate", "Float", "Exchange Rate", precision="9", description="To the company currency. Left empty when the currency is the company's."),
		F("amount_company", "Currency", "Amount in Company Currency", read_only=1, in_list_view=1, options="Company:company:default_currency"),
		F("is_estimate", "Check", "Estimate", description="Not yet invoiced. Replace with the real amount when the invoice arrives."),
		F("reference", "Data", "Invoice / Reference"),
		F("booked_voucher", "Data", "Landed Cost Voucher", read_only=1, no_copy=1),
	],
))

DOCTYPES.append(dict(
	name="Trade Shipment Link", istable=True,
	fields=[
		F("reference_doctype", "Link", "Document Type", options="DocType", reqd=1, in_list_view=1),
		F("reference_name", "Dynamic Link", "Document", options="reference_doctype", reqd=1, in_list_view=1),
		F("note", "Data", "Note", in_list_view=1),
	],
))

DOCTYPES.append(dict(
	name="Trade Shipment Item", istable=True,
	fields=[
		F("item_code", "Link", "Item", options="Item", reqd=1, in_list_view=1),
		F("description", "Data", "Description"),
		F("hs_code", "Link", "HS Code", options="Trade HS Code", in_list_view=1, fetch_from="item_code.trade_hs_code", fetch_if_empty=1),
		F("qty", "Float", "Quantity", in_list_view=1),
		F("uom", "Link", "Unit", options="UOM"),
		F("value", "Currency", "Value", reqd=1, in_list_view=1, options="currency", description="In the shipment currency."),
		F("country_of_origin", "Link", "Country of Origin", options="Country"),
		F("duty_estimate", "Currency", "Estimated Duty and Taxes", read_only=1, in_list_view=1, options="Company:company:default_currency"),
		F("unreviewed", "Check", "Rate Not Reviewed", read_only=1),
	],
))

DOCTYPES.append(dict(
	name="Trade Container", istable=True,
	fields=[
		F("container_no", "Data", "Container No.", reqd=1, in_list_view=1),
		F("size", "Select", "Size", default="40GP", in_list_view=1, options=SIZES),
		F("seal_no", "Data", "Seal No."),
		F("weight_kg", "Float", "Weight (kg)"),
		F("demurrage_tariff", "Link", "Demurrage Tariff", options="Trade Demurrage Tariff"),
		F("discharge_date", "Date", "Discharge Date", in_list_view=1),
		F("free_days", "Int", "Free Days"),
		F("free_days_end", "Date", "Last Free Day", read_only=1, in_list_view=1, description="The discharge day is not counted. Check how your shipping line counts and adjust the free days."),
		F("gate_out_date", "Date", "Collected From Port", in_list_view=1),
		F("empty_return_date", "Date", "Empty Returned", description="Charges stop at this date, or at the gate-out date if this is empty."),
		F("demurrage_days", "Int", "Chargeable Days", read_only=1),
		F("demurrage_amount", "Currency", "Demurrage", read_only=1, options="currency"),
		F("demurrage_booked", "Check", "Demurrage Booked", read_only=1, no_copy=1),
	],
))

DOCTYPES.append(dict(
	name="Trade Shipment Event", istable=True,
	fields=[
		F("event_time", "Datetime", "When", reqd=1, in_list_view=1),
		F("status", "Data", "What Happened", in_list_view=1),
		F("location", "Data", "Where", in_list_view=1),
		F("note", "Data", "Note"),
	],
))

# --------------------------------------------------------------------------- letter of credit tables
DOCTYPES.append(dict(
	name="Trade LC Shipment", istable=True,
	fields=[
		F("shipment", "Link", "Shipment", options="Trade Shipment", reqd=1, in_list_view=1),
		F("shipment_date", "Date", "Shipment Date", in_list_view=1),
		F("amount_used", "Currency", "Amount Used", reqd=1, in_list_view=1, options="currency"),
		F("presentation_deadline", "Date", "Present Documents By", read_only=1, in_list_view=1),
	],
))

DOCTYPES.append(dict(
	name="Trade LC Amendment", istable=True,
	fields=[
		F("amendment_no", "Data", "Amendment No.", in_list_view=1),
		F("amendment_date", "Date", "Date", in_list_view=1),
		F("description", "Small Text", "What Changed", in_list_view=1),
		F("new_amount", "Currency", "New Amount", options="currency"),
		F("new_expiry_date", "Date", "New Expiry"),
		F("new_latest_shipment_date", "Date", "New Latest Shipment"),
	],
))

DOCTYPES.append(dict(
	name="Trade LC Document", istable=True,
	fields=[
		F("document_type", "Link", "Document", options="Trade Document Type", reqd=1, in_list_view=1),
		F("copies", "Int", "Copies", in_list_view=1),
		F("status", "Select", "Status", default="Pending", in_list_view=1, options="Pending\nPresented\nDiscrepant\nAccepted"),
		F("discrepancy_note", "Small Text", "Discrepancy"),
	],
))

DOCTYPES.append(dict(
	name="Trade Letter of Credit", autoname="format:TLC-{YYYY}-{#####}", title_field="lc_number", icon="fa fa-university",
	search_fields="lc_number,issuing_bank,supplier,customer", perms="practice",
	fields=[
		S("Letter of Credit"),
		F("lc_type", "Select", "Type", reqd=1, set_only_once=1, in_list_view=1, in_standard_filter=1,
			options="Import (we are the applicant)\nExport (we are the beneficiary)"),
		F("lc_number", "Data", "L/C Number", reqd=1, in_list_view=1),
		F("status", "Select", "Status", default="Draft", in_list_view=1, in_standard_filter=1,
			options="Draft\nIssued\nAmended\nDocuments Presented\nAccepted\nPaid\nExpired\nCancelled"),
		C(),
		F("company", "Link", "Company", options="Company", reqd=1),
		F("supplier", "Link", "Supplier", options="Supplier", depends_on="eval:doc.lc_type && doc.lc_type.startsWith('Import')"),
		F("customer", "Link", "Customer", options="Customer", depends_on="eval:doc.lc_type && doc.lc_type.startsWith('Export')"),
		S("Bank"),
		F("issuing_bank", "Data", "Issuing Bank"),
		F("advising_bank", "Data", "Advising / Confirming Bank"),
		S("Amount"),
		F("currency", "Link", "Currency", options="Currency", reqd=1),
		F("amount", "Currency", "Amount", reqd=1, options="currency", in_list_view=1),
		F("tolerance_pct", "Percent", "Tolerance %", description="As written in the credit."),
		C(),
		F("margin_pct", "Percent", "Margin %", description="Cash the bank holds against the credit (imports)."),
		F("margin_amount", "Currency", "Margin Amount", read_only=1, options="currency"),
		F("utilised", "Currency", "Utilised", read_only=1, options="currency"),
		F("available", "Currency", "Available", read_only=1, options="currency", in_list_view=1),
		S("Terms and Dates"),
		F("payment_terms", "Select", "Payment Terms", default="At sight", options="At sight\nUsance\nDeferred"),
		F("usance_days", "Int", "Usance Days", depends_on="eval:doc.payment_terms != 'At sight'"),
		F("presentation_days", "Int", "Days to Present Documents", description="From the credit's terms. Empty = the default in Trade Settings."),
		C(),
		F("issue_date", "Date", "Issue Date"),
		F("latest_shipment_date", "Date", "Latest Shipment Date", in_list_view=1),
		F("expiry_date", "Date", "Expiry Date", in_list_view=1),
		S("Shipments"),
		F("shipments", "Table", "Shipments Under This Credit", options="Trade LC Shipment"),
		S("Required Documents"),
		F("documents", "Table", "Documents the Bank Requires", options="Trade LC Document"),
		S("Amendments"),
		F("amendments", "Table", "Amendments", options="Trade LC Amendment",
			description="A record of changes. Update the amount and dates above to match."),
		S("Notes"),
		F("notes", "Small Text", "Notes"),
	],
))

# --------------------------------------------------------------------------- the shipment file
DOCTYPES.append(dict(
	name="Trade Shipment", autoname="format:TSH-{YYYY}-{#####}", title_field="title", icon="fa fa-ship",
	search_fields="title,bl_number,acid_number,supplier,customer", perms="practice",
	fields=[
		S("Shipment"),
		F("title", "Data", "Title", in_list_view=1),
		F("direction", "Select", "Direction", reqd=1, set_only_once=1, in_list_view=1, in_standard_filter=1, options=DIRECTIONS),
		F("status", "Select", "Status", default="Draft", in_list_view=1, in_standard_filter=1, options=SHIPMENT_STATUS),
		F("responsible", "Link", "Responsible", options="User", description="Receives the reminders. Empty = the creator."),
		C(),
		F("company", "Link", "Company", options="Company", reqd=1),
		F("supplier", "Link", "Supplier", options="Supplier", depends_on="eval:doc.direction=='Import'", in_standard_filter=1),
		F("customer", "Link", "Customer", options="Customer", depends_on="eval:doc.direction=='Export'", in_standard_filter=1),
		F("currency", "Link", "Shipment Currency", options="Currency", reqd=1),
		F("exchange_rate", "Float", "Exchange Rate", precision="9", description="Shipment currency to the company currency. Used for the duty estimate."),
		S("Transport"),
		F("transport_mode", "Select", "Transport Mode", default="Sea", options="Sea\nAir\nLand"),
		F("incoterm", "Link", "Incoterm", options="Incoterm"),
		F("letter_of_credit", "Link", "Letter of Credit", options="Trade Letter of Credit"),
		F("shipping_line", "Data", "Shipping Line / Carrier"),
		C(),
		F("bl_number", "Data", "Bill of Lading / Air Waybill No.", in_list_view=1),
		F("vessel_name", "Data", "Vessel / Flight"),
		F("voyage_no", "Data", "Voyage No."),
		F("port_of_loading", "Data", "Port of Loading"),
		F("port_of_discharge", "Data", "Port of Discharge"),
		S("Dates"),
		F("etd", "Datetime", "Departure (ETD)", in_list_view=1),
		F("eta", "Datetime", "Arrival (ETA)", in_list_view=1),
		C(),
		F("arrival_date", "Date", "Actual Arrival"),
		F("customs_release_date", "Date", "Customs Release Date"),
		F("delivered_on", "Date", "Delivered On"),
		S("Egyptian Procedures", description=BY_HAND),
		F("acid_number", "Data", "ACID Number", description="Advance Cargo Information Declaration number."),
		F("aci_status", "Select", "ACI Status", default="Not started", in_standard_filter=1, options=STEP_STATUS),
		F("aci_submitted_on", "Datetime", "ACI Submitted On"),
		F("aci_deadline", "Datetime", "Start ACI By", read_only=1,
			description="Departure minus the hours set in Trade Settings. Confirm the current rule with your customs broker."),
		C(),
		F("nafeza_declaration_no", "Data", "Nafeza Declaration No."),
		F("customs_declaration_no", "Data", "Customs Declaration No."),
		F("customs_status", "Select", "Customs Clearance", default="Not started", options="Not started\nIn progress\nHeld\nReleased"),
		F("ucr_number", "Data", "UCR Number", depends_on="eval:doc.direction=='Export'"),
		F("ucr_status", "Select", "UCR Status", default="Not required", depends_on="eval:doc.direction=='Export'", options=STEP_STATUS),
		S("Documents"),
		F("documents", "Table", "Documents", options="Trade Shipment Document"),
		F("missing_documents", "Int", "Missing Required Documents", read_only=1, in_list_view=1),
		S("Goods"),
		F("items", "Table", "Goods", options="Trade Shipment Item"),
		F("duty_estimate_total", "Currency", "Estimated Duty and Taxes", read_only=1, options="Company:company:default_currency"),
		S("Costs"),
		F("costs", "Table", "Costs", options="Trade Shipment Cost"),
		F("total_costs", "Currency", "Total Costs", read_only=1, options="Company:company:default_currency"),
		S("Linked Documents"),
		F("links", "Table", "Purchase and Sales Documents", options="Trade Shipment Link",
			description="Link the purchase order, receipt and invoice, and the sales order and invoice of this shipment. Profit is worked out from the invoices."),
		S("Containers"),
		F("containers", "Table", "Containers", options="Trade Container"),
		S("Tracking"),
		F("events", "Table", "Events", options="Trade Shipment Event"),
		S("Notes"),
		F("notes", "Small Text", "Notes"),
	],
))

EXTRA_STRINGS += ['Trade Open Letters of Credit', 'Trade Open Shipments', 'Trade Shipments In Transit', 'Trade Shipments Missing Documents', 'Trade Shipments by Direction', 'Trade Shipments by Status', 'Trade Shipments per Month']
