"""Pure payment evidence and immutable amount checks for appointment checkout."""
import hashlib
import json
import re
from decimal import Decimal
from club100_core.accounting.promotion_rules import rupees
from club100_core.api.appointment_quote_rules import tender_quote


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def snapshot_hash(raw):
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def provider_id(value, prefix):
    if not isinstance(value, str) or not re.fullmatch(prefix + r'[a-zA-Z0-9_]{1,100}', value):
        raise ValueError('Invalid Razorpay identifier')
    return value


def check_split(snapshot):
    q = snapshot['quote']
    actual = tender_quote(q['amountPayable'], q['walletApplied'], q['walletApplied'], q['gstPercent'])
    for key in ('amountPayable', 'walletApplied', 'gatewayDue', 'netAmount', 'taxAmount'):
        if rupees(q[key]) != rupees(actual[key]):
            raise ValueError('Frozen appointment tender or tax mismatch')
    if q['currency'] != 'INR':
        raise ValueError('Invalid checkout currency')
    return actual


def order_payload(appointment_id, raw):
    s = json.loads(raw)
    q = check_split(s)
    due = rupees(q['gatewayDue'])
    if due <= 0 or s['appointment'] != appointment_id:
        raise ValueError('Gateway order requires a matching nonzero amount')
    receipt = 'APPT-' + appointment_id
    if len(receipt) > 40:
        raise ValueError('Appointment receipt too long')
    return dict(amount=int(due * 100), currency='INR', receipt=receipt,
                notes={'club100_appointment': appointment_id, 'club100_snapshot': snapshot_hash(raw)})


def check_order(order, payload, expected_id=None, paid=False):
    identifier = provider_id(order.get('id'), 'order_')
    if expected_id and identifier != expected_id:
        raise ValueError('Razorpay order identity mismatch')
    if (type(order.get('amount')) is not int or order['amount'] != payload['amount']
            or order.get('currency') != 'INR' or order.get('receipt') != payload['receipt']
            or any((order.get('notes') or {}).get(k) != v for k,v in payload['notes'].items())):
        raise ValueError('Razorpay order differs from frozen appointment')
    if paid:
        if (order.get('status') != 'paid' or type(order.get('amount_paid')) is not int
                or order['amount_paid'] != payload['amount'] or order.get('amount_due') != 0):
            raise ValueError('Razorpay order is not fully paid')
    elif (order.get('status') != 'created' or order.get('amount_paid') != 0
          or order.get('amount_due') != payload['amount']):
        raise ValueError('Razorpay order is not an unused order')
    return identifier


def check_payment(payment, order_id, payment_id, amount):
    provider_id(payment_id, 'pay_')
    if (payment.get('id') != payment_id or payment.get('order_id') != order_id
            or type(payment.get('amount')) is not int or payment['amount'] != amount
            or payment.get('currency') != 'INR' or payment.get('status') != 'captured'
            or payment.get('captured') is not True or payment.get('amount_refunded') != 0):
        raise ValueError('Captured payment identity, currency, amount or status mismatch')
    return payment_id
