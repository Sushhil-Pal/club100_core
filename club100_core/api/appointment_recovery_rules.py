"""Conservative classification of read-only gateway evidence; no side effects."""

def classify(order, collection, payload, order_id):
    if (order.get('id') != order_id or order.get('currency') != 'INR'
            or type(order.get('amount')) is not int or order['amount'] != payload['amount']
            or order.get('receipt') != payload['receipt']
            or not isinstance(order.get('notes'), dict)
            or any(order['notes'].get(k) != v for k,v in payload['notes'].items())):
        raise ValueError('Order does not match frozen appointment')
    items = collection.get('items')
    if (not isinstance(items, list) or type(collection.get('count')) is not int
            or collection['count'] != len(items) or len(items) >= 10):
        raise ValueError('Incomplete or ambiguous order payment collection')
    seen = set()
    for p in items:
        if (not isinstance(p, dict) or p.get('order_id') != order_id
                or p.get('currency') != 'INR' or type(p.get('amount')) is not int
                or p['amount'] != payload['amount'] or not isinstance(p.get('id'), str)
                or not p['id'].startswith('pay_') or p['id'] in seen):
            raise ValueError('Unexpected payment identity or amount')
        seen.add(p['id'])
    captures = [p for p in items if p.get('status') == 'captured']
    if len(captures) == 1 and all(p.get('status') == 'failed' for p in items if p is not captures[0]):
        return 'captured', captures[0]['id']  # finalizer independently validates evidence
    if captures or any(p.get('status') != 'failed' for p in items):
        return 'uncertain', None
    if (order.get('status') in ('created', 'attempted')
            and type(order.get('amount_paid')) is int and order['amount_paid'] == 0
            and type(order.get('amount_due')) is int and order['amount_due'] == payload['amount']):
        return 'unpaid', None
    return 'uncertain', None
