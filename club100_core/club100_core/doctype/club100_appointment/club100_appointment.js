// Local Administrator finance actions. All authorization is enforced on the server.
frappe.ui.form.on('Club100 Appointment', {
    refresh(frm) {
        if (frm.is_new() || frappe.session.user !== 'Administrator' || frm.is_dirty()) return;
        const group = __('Finance Actions');
        const call = async (action, args = {}, reload = false) => {
            const r = await frappe.call({
                method: 'club100_core.api.appointment_finance_desk.' + action,
                type: 'POST', args: {appointment_id: frm.doc.name, ...args},
                freeze: true, freeze_message: __('Checking finance records…')
            });
            if (reload) await frm.reload_doc();
            const d = new frappe.ui.Dialog({title: __('Finance result'), fields: [{fieldname: 'result', fieldtype: 'HTML'}]});
            const root = d.fields_dict.result.$wrapper.empty();
            const data = r.message || {};
            const labels = {appointment: 'Appointment', status: 'Status', gross: 'Total refund (INR)', gateway: 'Gateway amount (INR)', wallet: 'Wallet amount (INR)', provider_state: 'Gateway evidence', ready_to_resolve: 'Ready to resolve', result: 'Result', refund_id: 'Razorpay refund ID', refund_resolved_by: 'Resolved by', refund_resolved_at: 'Resolved at', idempotent: 'Previously resolved', rolled_back: 'Simulation rolled back'};
            const links = {sales_invoice: ['Sales Invoice', 'Original invoice'], invoice: ['Sales Invoice', 'Original invoice'], credit_note: ['Sales Invoice', 'Credit note'], refund_credit_note: ['Sales Invoice', 'Credit note'], gateway_payment_entry: ['Payment Entry', 'Original gateway payment'], gateway_refund_entry: ['Payment Entry', 'Gateway refund'], refund_gateway_entry: ['Payment Entry', 'Gateway refund'], wallet_journal_entry: ['Journal Entry', 'Original wallet journal'], wallet_refund_entry: ['Journal Entry', 'Wallet restoration journal'], refund_wallet_entry: ['Journal Entry', 'Wallet restoration journal'], capture_journal: ['Journal Entry', 'Late capture journal'], refund_capture_journal: ['Journal Entry', 'Late capture journal'], refund_journal: ['Journal Entry', 'Late capture refund journal']};
            const table = $('<table>').addClass('table table-bordered').appendTo(root);
            const row = (label, value) => {
                const tr = $('<tr>').appendTo(table);
                $('<th>').css('width', '42%').text(__(label)).appendTo(tr);
                $('<td>').css('overflow-wrap', 'anywhere').append(value).appendTo(tr);
            };
            for (const [key, label] of Object.entries(labels)) {
                const value = data[key];
                if (value !== null && value !== undefined) row(label, $('<span>').text(typeof value === 'boolean' ? __(value ? 'Yes' : 'No') : String(value)));
            }
            for (const [key, [dt, label]] of Object.entries(links)) {
                const name = data[key];
                if (!name) continue;
                const value = data.status === 'Simulation Passed' ? $('<span>').text(name + ' (rolled back)') : $('<a>').attr('href', '/app/' + dt.toLowerCase().replace(/ /g, '-') + '/' + encodeURIComponent(name)).text(name);
                row(label, value);
            }
            const details = $('<details>').appendTo(root);
            $('<summary>').text(__('Technical details')).appendTo(details);
            $('<pre>').css({'white-space': 'pre-wrap', 'overflow-wrap': 'anywhere'}).text(JSON.stringify(data, null, 2)).appendTo(details);
            d.show();
        };
        const ask = (action, title, confirm = false) => {
            const fields = [];
            if (action === 'approve') fields.push({fieldname: 'reason', label: __('Cancellation reason'), fieldtype: 'Small Text', reqd: 1});
            else fields.push({fieldname: 'refund_id', label: __('Processed Razorpay refund ID (blank for wallet-only or initial preview)'), fieldtype: 'Data', reqd: action !== 'preview' && Number(frm.doc.gateway_due_amount) > 0 ? 1 : 0});
            if (confirm) fields.push({fieldname: 'confirmation', label: __('Type appointment ID to confirm: {0}', [frm.doc.name]), fieldtype: 'Data', reqd: 1});
            frappe.prompt(fields, values => {
                if (confirm && values.confirmation !== frm.doc.name) { frappe.msgprint(__('Appointment confirmation does not match.')); return; }
                call(action, values, confirm);
            }, title, confirm ? __('Confirm') : __('Continue'));
        };
        if (frm.doc.status === 'Confirmed') {
            frm.add_custom_button(__('Approve cancellation'), () => ask('approve', __('Cancel appointment (no refund issued)'), true), group);
        } else if (['Refund Pending', 'Review'].includes(frm.doc.status)) {
            frm.add_custom_button(__('Preview / verify refund'), () => ask('preview', __('Read-only refund evidence')), group);
            if (frm.doc.status === 'Refund Pending') frm.add_custom_button(__('Simulate accounting'), () => ask('simulate', __('Rollback simulation')), group);
            frm.add_custom_button(__('Resolve refund'), () => ask('resolve', __('Post refund accounting — no external refund initiated'), true), group);
        } else if (frm.doc.status === 'Refunded') {
            frm.add_custom_button(__('View refund audit'), () => call('audit'), group);
        }
    }
});
