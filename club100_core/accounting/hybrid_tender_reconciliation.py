"""Administrative metadata repair; never invokes settlement, capture or voucher posting."""
import json
from decimal import Decimal
import frappe
from club100_core.accounting import hybrid_reservations as reservations
from club100_core.accounting.hybrid_runtime import _ledger_rows


def require(condition, message):
    if not condition:
        raise ValueError(message)


def money(value):
    d = Decimal(str(value if value is not None and value != '' else 0))
    require(d.is_finite() and d == d.quantize(Decimal('0.01')), 'Invalid monetary precision')
    return d


def one(doctype, filters):
    names = frappe.get_all(doctype, filters=filters, pluck='name', limit_page_length=2)
    require(len(names) == 1, 'Expected exactly one ' + doctype)
    frappe.db.sql('SELECT name FROM `tab' + doctype + '` WHERE name=%s FOR UPDATE', names[0])
    return frappe.get_doc(doctype, names[0])


def check_capture(h, kind, amount):
    key = h.get(kind + '_reservation_key')
    allocations = json.loads(h.get(kind + '_allocations_json') or '[]')
    if not amount:
        require(not key and not allocations, 'Unexpected zero-value reservation')
        return {}
    require(key and allocations, 'Missing reservation or allocations')
    r = one('Club100 Wallet Reservation', {'reservation_key': key})
    require(r.status == 'Captured' and r.captured_at and not r.refunded_at and not r.released_at,
            'Reservation is not an unreversed capture')
    require(r.member == h.member and r.reference == h.enrollment and r.currency == 'INR'
            and money(r.total_amount) == amount, 'Reservation identity or amount mismatch')
    expected, sources = {}, {}
    for a in allocations:
        grant, source, value = a['grant'], a['source'], money(a['amount'])
        require(grant and grant not in expected and value > 0, 'Invalid allocation')
        require((source == 'Promotion') == (kind == 'promotion'), 'Incorrect funding classification')
        expected[grant] = value
        sources[source] = sources.get(source, Decimal(0)) + value
    require(sum(expected.values()) == amount, 'Allocation total mismatch')
    require(sorted(row.grant for row in r.items) == sorted(expected), 'Reservation grant mismatch')
    rows = _ledger_rows(r)
    # Also detect unexpected spend rows, not just missing expected event keys.
    all_rows = frappe.db.sql('SELECT event_key FROM `tabClub100 Wallet Ledger` WHERE event_key LIKE %s',
                             ('WALLET:SPEND:' + r.name + ':%',), as_dict=True)
    require(len(rows) == len(all_rows) == len(expected), 'Ledger row count mismatch')
    require(len({row['grant'] for row in rows}) == len(expected), 'Duplicate ledger grant')
    for row in rows:
        grant = row['grant']
        require(grant in expected and row['event_key'] == 'WALLET:SPEND:' + r.name + ':' + grant
                and row['wallet'] == r.wallet and row['member'] == h.member
                and row['reference'] == h.enrollment and row['currency'] == 'INR'
                and row['entry_type'] == 'Spend' and money(row['amount']) == -expected[grant],
                'Captured ledger identity or amount mismatch')
    return sources


def validate(enrollment):
    e, h = reservations._get_locked(enrollment)
    require(e.name == enrollment and h.enrollment == e.name and h.member == e.member,
            'Hybrid identity mismatch')
    require(frappe.db.count('Club100 Hybrid Checkout', {'enrollment': e.name}) == 1,
            'Multiple hybrid records')
    require(e.payment_status == 'Paid' and e.razorpay_capture_verified == 1
            and h.status == 'Captured' and h.captured_at and not h.refunded_at
            and not h.refund_reference and not h.released_at and not h.review_reason,
            'Not an unrefunded verified hybrid settlement')
    require(e.payment_id and h.payment_reference == e.payment_id, 'Payment identity mismatch')
    a = one('Club100 Membership Accounting', {'enrollment': e.name})
    ev = one('Club100 Hybrid Payment Evidence', {'enrollment': e.name})
    require(ev.state == 'Settled' and ev.provider_status == 'captured'
            and ev.member == e.member and ev.hybrid_checkout == h.name
            and ev.razorpay_payment_id == e.payment_id and ev.razorpay_order_id == e.payment_order_id,
            'Provider evidence mismatch')
    original, promo, funded, gateway = map(money, (h.original_price, h.promotion_discount,
                                                   h.funded_wallet_tender, h.gateway_due))
    require(original > 0 and promo >= 0 and funded >= 0 and gateway > 0
            and original == money(e.amount_payable) and original - promo == funded + gateway
            and money(ev.amount_paise) == gateway * 100, 'Frozen tender mismatch')
    require(a.status == 'Posted' and a.member == e.member and a.currency == 'INR'
            and a.sales_invoice == e.sales_invoice and a.sales_invoice
            and not any(a.get(k) for k in ('credit_note', 'gateway_refund_entry', 'wallet_refund_entry'))
            and money(a.gross) == funded + gateway and money(a.wallet_paid) == funded
            and money(a.gateway_paid) == gateway, 'Accounting mapping mismatch or refund')
    invoice = frappe.get_doc('Sales Invoice', a.sales_invoice)
    require(invoice.docstatus == 1 and invoice.customer == a.customer and invoice.currency == 'INR'
            and money(invoice.grand_total) == funded + gateway and money(invoice.outstanding_amount) == 0,
            'Invoice mismatch')
    p = frappe.get_doc('Payment Entry', a.gateway_payment_entry)
    require(p.docstatus == 1 and p.party == a.customer and p.reference_no == e.payment_id
            and money(p.paid_amount) == gateway and money(p.received_amount) == gateway
            and len(p.references) == 1 and p.references[0].reference_doctype == 'Sales Invoice'
            and p.references[0].reference_name == invoice.name
            and money(p.references[0].allocated_amount) == gateway, 'Payment Entry mismatch')
    if funded:
        j = frappe.get_doc('Journal Entry', a.wallet_journal_entry)
        credits = [r for r in j.accounts if r.reference_type == 'Sales Invoice'
                   and r.reference_name == invoice.name and r.party == a.customer]
        require(j.docstatus == 1 and len(credits) == 1
                and money(credits[0].credit_in_account_currency) == funded, 'Wallet Journal mismatch')
    else:
        require(not a.wallet_journal_entry, 'Unexpected wallet Journal Entry')
    sources = check_capture(h, 'funded', funded)
    check_capture(h, 'promotion', promo)
    require(sources == {k: money(v) for k, v in json.loads(a.wallet_sources_json or '{}').items()},
            'Accounting wallet sources mismatch')
    before = (money(e.wallet_applied_amount), money(e.gateway_due_amount))
    after = (funded, gateway)
    require(all(b == 0 or b == t for b, t in zip(before, after)), 'Unexpected existing nonzero tender; manual review')
    return {'enrollment': e.name, 'before': list(map(str, before)), 'after': list(map(str, after)),
            'status': 'Already consistent' if before == after else 'Correction required'}


def run(enrollment_ids, apply=False, confirm_site=None):
    """Explicit IDs only; all-or-nothing; call via bench execute as Administrator."""
    require(frappe.session.user == 'Administrator', 'Administrator required')
    require(type(apply) is bool, 'apply must be boolean')
    require(isinstance(enrollment_ids, list) and enrollment_ids and len(enrollment_ids) <= 50
            and all(isinstance(x, str) and x.strip() for x in enrollment_ids)
            and len(set(enrollment_ids)) == len(enrollment_ids), 'Provide 1–50 unique Enrollment IDs')
    if apply:
        require(confirm_site == frappe.local.site, 'Explicit matching confirm_site required')
    try:
        rows = [validate(x) for x in sorted(enrollment_ids)]
        pending = [r for r in rows if r['status'] == 'Correction required']
        if apply:
            for r in pending:
                frappe.db.set_value('Club100 Enrollment', r['enrollment'],
                    {'wallet_applied_amount': Decimal(r['after'][0]),
                     'gateway_due_amount': Decimal(r['after'][1])}, update_modified=False)
                r['status'] = 'Corrected'
            frappe.db.commit()
        else:
            frappe.db.rollback()
        return {'site': frappe.local.site, 'mode': 'apply' if apply else 'dry-run',
                'checked': len(rows), 'corrections_required': len(pending) if not apply else 0,
                'corrected': len(pending) if apply else 0, 'records': rows}
    except Exception:
        frappe.db.rollback()
        raise
