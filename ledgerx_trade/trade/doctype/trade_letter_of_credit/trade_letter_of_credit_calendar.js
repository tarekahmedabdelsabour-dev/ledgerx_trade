frappe.views.calendar["Trade Letter of Credit"] = {
	field_map: { start: "expiry_date", end: "expiry_date", id: "name", title: "lc_number" },
	get_events_method: "frappe.desk.calendar.get_events",
};
