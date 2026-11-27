"""Read-only regression of normal and shared Hybrid commercial settlement rules."""
import json
from unittest.mock import patch

import frappe
from club100_core.accounting import settlement as a
from club100_core.api import commercial_snapshot as s
from club100_core.api import enrollment as legacy
from club100_core.api.program_pricing import resolve


def run(enrollment_id=None):
    # Synthetic altered offering pricing; never modify the actual masters.
    price = dict(resolve('Everyday Fitness', 'Self', 1))
    price.update(monthly_equivalent='899.00', amount_payable='899.00')
    doc = frappe.new_doc('Club100 Enrollment')
    doc.update(dict(program=price['program'], plan=price['plan'],
                    pricing_model='Online Plan', is_trial=0,
                    membership_duration_months=1,
                    monthly_equivalent=899, amount_payable=899))
    s.attach(doc, price)
    raw = doc.get(s.FIELD)
    count = 0
    # These assertions intentionally make current pricing/Plan Item resolution
    # unavailable. A valid V1 settlement must not consult either.
    with patch.object(legacy, '_get_price', side_effect=AssertionError('Current price lookup')) as lp, \
         patch.object(a, 'membership_item_for_plan', side_effect=AssertionError('Current Plan Item lookup')) as pi:
        assert a.validate_membership_price(doc)['amount_payable'] == '899.00'
        count += 1
        assert a.membership_item_for_enrollment(doc) == price['billing_item']
        count += 1
        for key, value in [('amount_payable', 799), ('monthly_equivalent', 799),
                           ('program', 'Other'), ('plan', 'Other'),
                           ('membership_duration_months', 3), (s.FIELD, '{bad'),
                           (s.FIELD, json.dumps(dict(json.loads(raw), version=2)))]:
            prior = doc.get(key)
            doc.set(key, value)
            try:
                a.validate_membership_price(doc)
            except frappe.ValidationError:
                count += 1
            else:
                raise AssertionError('Accepted invalid frozen contract: ' + key)
            finally:
                doc.set(key, prior)
        # An invalid/deleted/disabled frozen item must not fall back.
        with patch.object(a, 'validate_membership_item', side_effect=ValueError('Item unavailable')):
            try:
                a.membership_item_for_enrollment(doc)
            except ValueError:
                count += 1
            else:
                raise AssertionError('Accepted unavailable frozen Item')
        lp.assert_not_called(); pi.assert_not_called()
        count += 1
    # Legacy contract remains the original static price matrix.
    doc.set(s.FIELD, None)
    doc.monthly_equivalent = 799
    doc.amount_payable = 799
    assert a.validate_membership_price(doc) is None
    count += 1
    assert a.membership_item_for_enrollment(doc) == a.membership_item_for_plan(doc.plan)
    count += 1
    doc.amount_payable = 899
    try:
        a.validate_membership_price(doc)
    except ValueError:
        count += 1
    else:
        raise AssertionError('Accepted divergent legacy price')
    result = {'status':'PASS', 'checks':count, 'database_writes':0}
    if enrollment_id:
        # Actual paid fixture: read the same document and validation functions
        # used by post_one, but never call post_one, submit or save.
        stored = a._enrollment(enrollment_id)
        contract = a.commercial_contract_for_enrollment(stored)
        assert contract is not None, 'Expected a persisted V1 contract'
        item = a.membership_item_for_enrollment(stored)
        record = frappe.db.get_value('Club100 Membership Accounting',
                    {'enrollment': stored.name}, ['status','billing_item','sales_invoice','gross'], as_dict=True)
        assert record and record.status == 'Posted'
        assert record.billing_item == item and record.sales_invoice == stored.sales_invoice
        assert a.money(record.gross) == a.money(contract['amount_payable'])
        invoice = frappe.get_doc('Sales Invoice', stored.sales_invoice)
        assert invoice.docstatus == 1 and a.money(invoice.outstanding_amount) == 0
        assert len(invoice.items) == 1 and invoice.items[0].item_code == item
        assert a.money(invoice.grand_total) == a.money(contract['amount_payable'])
        result['persisted'] = {'enrollment': stored.name, 'invoice':invoice.name,
                    'billing_item':item, 'amount':contract['amount_payable'], 'status':'PASS'}
    return result
