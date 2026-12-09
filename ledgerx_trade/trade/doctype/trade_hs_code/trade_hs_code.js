frappe.ui.form.on("Trade HS Code", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.review_status === "Reviewed" || frm.is_dirty()) return;
		frm.add_custom_button(__("Mark as reviewed"), () =>
			frappe.call({ method: "ledgerx_trade.api.mark_hs_reviewed", type: "POST", args: { hs_code: frm.doc.name }, freeze: true, callback: () => frm.reload_doc() }));
	},
});
