"""Local Administrator Desk adapter; no outbound gateway refund initiation."""
import frappe
from club100_core.api import appointment_payments as pay
from club100_core.api import appointment_cancellation as cancellation
from club100_core.api import appointment_refunds as refunds
from club100_core.api import appointment_refund_review as review


def _authorize(appointment_id):
    pay.runtime.require_finance()
    pay._config()
    doc = frappe.get_doc(pay.APPOINTMENT, appointment_id)
    doc.check_permission('read')
    return doc


def _confirm(appointment_id, confirmation):
    if confirmation != appointment_id:
        frappe.throw('Explicit appointment confirmation required.')


@frappe.whitelist(methods=['POST'])
def approve(appointment_id, reason, confirmation):
    _authorize(appointment_id)
    _confirm(appointment_id, confirmation)
    return cancellation.approve(appointment_id, reason)


@frappe.whitelist(methods=['POST'])
def preview(appointment_id, refund_id=None):
    doc = _authorize(appointment_id)
    refund_id = str(refund_id or '').strip() or None
    if doc.status == 'Review':
        return review.preview(appointment_id, refund_id)
    if doc.status == 'Refund Pending':
        return refunds.preview(appointment_id, refund_id)
    frappe.throw('Appointment is not awaiting refund resolution.')


@frappe.whitelist(methods=['POST'])
def simulate(appointment_id, refund_id=None):
    doc = _authorize(appointment_id)
    if doc.status != 'Refund Pending':
        frappe.throw('Only cancelled paid appointments support simulation.')
    return refunds.resolve(appointment_id, str(refund_id or '').strip() or None, commit=False)


@frappe.whitelist(methods=['POST'])
def resolve(appointment_id, confirmation, refund_id=None):
    doc = _authorize(appointment_id)
    _confirm(appointment_id, confirmation)
    refund_id = str(refund_id or '').strip() or None
    if doc.status == 'Review':
        return review.resolve(appointment_id, refund_id, pay.runtime.liability_account())
    if doc.status == 'Refund Pending':
        return refunds.resolve(appointment_id, refund_id, commit=True)
    frappe.throw('Appointment is not awaiting refund resolution. Reload the form.')


@frappe.whitelist(methods=['POST'])
def audit(appointment_id):
    doc = _authorize(appointment_id)
    if doc.status != 'Refunded':
        frappe.throw('Refunded appointment required.')
    # Display persisted references only. Do not call a mutating resolver from audit.
    fields = ('status', 'sales_invoice', 'gateway_payment_entry', 'wallet_journal_entry',
              'refund_id', 'refund_credit_note', 'refund_gateway_entry', 'refund_wallet_entry',
              'refund_capture_journal', 'refund_journal', 'refund_resolved_by', 'refund_resolved_at')
    return dict(appointment=doc.name, **{k: doc.get(k) for k in fields})
