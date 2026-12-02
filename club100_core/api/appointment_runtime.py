"""Independent appointment runtime gates. No membership configuration mutation."""
import frappe


def _flag(key):
    return str(frappe.conf.get(key, 0)).strip() == '1'


def local():
    return frappe.local.site == 'club100.local'


def mode_ok():
    mode = str(frappe.conf.get('razorpay_mode') or ('test' if local() else '')).strip().lower()
    return mode == ('test' if local() else 'live')


def access_enabled():
    return (_flag('club100_appointment_hold_uat') if local()
            else _flag('club100_appointment_access_enabled'))


def recovery_enabled():
    return mode_ok() and (_flag('club100_appointment_hold_uat') and _flag('club100_appointment_payment_uat') if local()
                          else _flag('club100_appointment_recovery_enabled'))


def checkout_enabled():
    key = 'club100_appointment_checkout_enabled'
    enabled = local() if frappe.conf.get(key) is None else _flag(key)
    return access_enabled() and recovery_enabled() and enabled


def require_checkout():
    if not checkout_enabled():
        frappe.throw('New appointment checkout is disabled.', frappe.PermissionError)


def require_recovery():
    if not recovery_enabled():
        frappe.throw('Appointment payment recovery is disabled.', frappe.PermissionError)


def require_finance():
    if frappe.session.user != 'Administrator' or not mode_ok() or not (local() and recovery_enabled() or not local() and _flag('club100_appointment_finance_enabled')):
        frappe.throw('Appointment finance authorization required.', frappe.PermissionError)
    # Production posting currently uses current date; require explicit accounting sign-off.
    if not local() and not _flag('club100_appointment_refund_posting_approved'):
        frappe.throw('Appointment refund posting policy is not approved.', frappe.PermissionError)


def liability_account():
    account = str(frappe.conf.get('club100_appointment_refund_liability_account') or '').strip()
    if not account and local():
        account = 'Unallocated Gateway Receipts - Club'
    if not account:
        frappe.throw('Configure appointment refund liability account.')
    return account
