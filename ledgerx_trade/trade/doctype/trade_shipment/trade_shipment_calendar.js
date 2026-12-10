frappe.views.calendar["Trade Shipment"] = {
	field_map: { start: "etd", end: "eta", id: "name", title: "title", allDay: "allDay" },
	get_events_method: "frappe.desk.calendar.get_events",
};
