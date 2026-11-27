"""Read-only candidate validation and mocked Customer provisioning contract."""
from unittest.mock import patch
import frappe
from club100_core.accounting import website_accounting as w, settlement as s, billing_customer as b


def run(enrollment_id):
    s._admin()
    doc = frappe.get_doc('Club100 Enrollment', enrollment_id)
    contract = w.validate_unposted(doc)
    checks = 1
    for key, value in [('website_source', 'PWA Commerce'), ('is_trial', 1),
                       ('payment_status', 'Pending'), ('status', 'Cancelled'),
                       ('member', None), ('payment_gateway', 'Club100 Wallet'),
                       ('payment_order_id', None), ('payment_id', None),
                       ('payment_date', None), ('razorpay_capture_verified', 0),
                       ('wallet_applied_amount', 1), ('wallet_reservation_key', 'invalid'),
                       ('commercial_snapshot_json', None)]:
        old = doc.get(key)
        doc.set(key, value)
        try:
            w.validate_candidate(doc)
        except ValueError:
            checks += 1
        else:
            raise AssertionError('Accepted invalid candidate: ' + key)
        finally:
            doc.set(key, old)
    with patch.object(frappe.db, 'exists', return_value=True):
        try:
            w.validate_unposted(doc)
        except ValueError:
            checks += 1
        else:
            raise AssertionError('Accepted duplicate payment identity')
    with patch.object(w, 'validate_unposted', return_value=contract), \
         patch.object(s, '_config', return_value={'company':'Test Company'}), \
         patch.object(frappe.db, 'exists', return_value=True), \
         patch.object(b, 'ensure_customer_for_member') as ensure, \
         patch.object(b, 'require_existing_for_member', return_value='Test Customer') as require:
        assert w.prepare_customer(doc) == 'Test Customer'
        ensure.assert_called_once_with(doc.member, 'Test Company')
        require.assert_called_once_with(doc.member, 'Test Company')
        checks += 1
    # Existing generic settlement remains closed to Website in this stage.
    try:
        s._enrollment(doc.name)
    except ValueError:
        checks += 1
    else:
        raise AssertionError('Website posting unexpectedly enabled')
    return {'status':'PASS','checks':checks,'database_writes':0,
            'candidate':w.inspect_candidate(enrollment_id)}
