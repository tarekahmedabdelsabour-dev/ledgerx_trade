frappe.query_reports["Shipment Profitability"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
		{ fieldname: "direction", label: __("Direction"), fieldtype: "Select", options: "\nImport\nExport" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nDraft\nBooked\nIn Transit\nArrived\nCustoms Clearance\nCleared\nDelivered\nClosed\nCancelled" },
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date" },
	],
};
