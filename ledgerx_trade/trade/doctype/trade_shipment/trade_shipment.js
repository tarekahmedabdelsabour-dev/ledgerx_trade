frappe.ui.form.on("Trade Shipment", {
	refresh(frm) {
		if (frm.is_new()) {
			frm.add_custom_button(__("Create from CRM"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Create from CRM"),
					fields: [
						{ fieldname: "deal", fieldtype: "Link", options: "CRM Deal", label: __("CRM Deal"), reqd: 1 },
						{ fieldname: "direction", fieldtype: "Select", label: __("Direction"), options: "Export\nImport", default: "Export", reqd: 1 },
					],
					primary_action_label: __("Create"),
					primary_action(v) {
						frappe.call({
							method: "ledgerx_trade.api.create_shipment_from_crm", type: "POST", args: v, freeze: true,
							callback: (r) => { d.hide(); r.message && frappe.set_route("Form", "Trade Shipment", r.message.shipment); },
						});
					},
				});
				d.show();
			});
			return;
		}
		const call = (method, args, done) => {
			if (frm.is_dirty()) {
				frappe.msgprint(__("Save the shipment first"));
				return;
			}
			frappe.call({ method: "ledgerx_trade.api." + method, type: "POST", args: Object.assign({ shipment: frm.doc.name }, args || {}), freeze: true, callback: (r) => done && done(r.message) });
		};

		frm.add_custom_button(__("Open chat room"), () => {
			frappe.call({
				method: "ledgerx_trade.api.open_shipment_chat", type: "POST", args: { shipment: frm.doc.name }, freeze: true,
				callback: (r) => r.message && window.open(
					"/raven" + (r.message.workspace ? "/" + encodeURIComponent(r.message.workspace) + "/" + encodeURIComponent(r.message.channel) : ""), "_blank"),
			});
		}, __("Actions"));

		frm.add_custom_button(__("Apply documents template"), () => call("apply_template", {}, (m) => {
			frappe.show_alert({ message: __("{0} documents added to the checklist", [m.added]), indicator: "green" });
			frm.reload_doc();
		}), __("Documents"));

		frm.add_custom_button(__("Upload documents"), () => {
			frappe.prompt({ fieldname: "document_type", fieldtype: "Link", options: "Trade Document Type", label: __("Document Type"), reqd: 1 },
				(v) => {
					new frappe.ui.FileUploader({
						allow_multiple: true,
						make_attachments_public: false,
						restrictions: { allowed_file_types: ["image/*", ".pdf"] },
						on_success: (file) => {
							frm._pending_files = frm._pending_files || [];
							frm._pending_files.push(file.file_url);
							clearTimeout(frm._pending_timer);
							// files arrive one by one: wait until the batch stops growing, then file them together
							frm._pending_timer = setTimeout(() => {
								const urls = frm._pending_files;
								frm._pending_files = [];
								call("add_shipment_documents", { file_urls: urls, document_type: v.document_type }, (m) => {
									frappe.show_alert({ message: __("{0} documents added", [m.added]), indicator: "green" });
									frm.reload_doc();
								});
							}, 1500);
						},
					});
				}, __("Choose the document type for these files"));
		}, __("Documents"));

		frm.add_custom_button(__("Add estimated duty"), () => call("add_duty_estimate", {}, (m) => {
			if (m.unreviewed) frappe.msgprint(__("{0} items have no reviewed duty rate: their duty is not in the estimate", [m.unreviewed]));
			frm.reload_doc();
		}), __("Costs"));

		if (frm.doc.direction === "Import") {
			frm.add_custom_button(__("Book landed cost"), () => call("book_landed_cost", {}, (m) => {
				frappe.show_alert({ message: __("Landed cost voucher {0} created as a draft", [m.voucher]), indicator: "green" });
				frm.reload_doc();
			}), __("Costs"));
		}

		const vouchers = [...new Set((frm.doc.costs || []).map((c) => c.booked_voucher).filter(Boolean))];
		if (vouchers.length) {
			frm.add_custom_button(__("Release booked costs"), () => {
				frappe.prompt({ fieldname: "voucher", fieldtype: "Select", label: __("Landed Cost Voucher"), reqd: 1, options: vouchers },
					(v) => call("unbook_landed_cost", { voucher: v.voucher }, () => frm.reload_doc()), __("Release booked costs"));
			}, __("Costs"));
		}

		const waiting = (frm.doc.containers || []).filter((c) => !c.demurrage_booked && c.demurrage_amount > 0);
		if (waiting.length) {
			frm.add_custom_button(__("Book demurrage"), () => {
				frappe.prompt({ fieldname: "container", fieldtype: "Select", label: __("Container No."), reqd: 1,
					options: waiting.map((c) => ({ label: c.container_no, value: c.name })) },
					(v) => call("book_demurrage", { container: v.container }, () => frm.reload_doc()), __("Book demurrage"));
			}, __("Costs"));
		}

		frm.add_custom_button(__("Show profit"), () => call("shipment_profit", {}, (p) => {
			const cur = p.currency;
			const f = (v) => format_currency(v, cur);
			let html = `<table class="table table-bordered"><tr><td>${__("Revenue")}</td><td>${f(p.revenue)}</td></tr>
				<tr><td>${__("Goods")}</td><td>${f(p.goods)}</td></tr><tr><td>${__("Costs")}</td><td>${f(p.costs)}</td></tr>
				<tr><td><b>${__("Profit")}</b></td><td><b>${f(p.profit)}</b></td></tr>
				<tr><td>${__("Margin")}</td><td>${p.margin_pct === null ? "-" : p.margin_pct + "%"}</td></tr></table>`;
			if (p.hidden_invoices) html += `<p class="text-muted">${__("{0} linked invoices are not visible to you and are not counted", [p.hidden_invoices])}</p>`;
			if (p.no_sales_invoice) html += `<p class="text-muted">${__("The invoices linked to this shipment have no sales invoice yet")}</p>`;
			frappe.msgprint({ title: __("Show profit"), message: html });
		}), __("Costs"));

		if (frm.doc.missing_documents) {
			frm.dashboard.add_comment(__("{0} required documents are still missing", [frm.doc.missing_documents]), "orange", true);
		}
	},
});

frappe.ui.form.on("Trade Shipment Cost", {
	costs_add(frm, cdt, cdn) {
		if (frm.doc.currency) frappe.model.set_value(cdt, cdn, "currency", frm.doc.currency);
	},
});
