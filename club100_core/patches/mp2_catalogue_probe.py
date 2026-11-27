"""Read-only catalogue integration checks for current configuration."""
from unittest.mock import patch
import frappe
from club100_core.api import program_catalogue as catalogue, program_pricing as pricing


def run(member_id='C100-MEM-00266'):
    member = frappe.get_doc('Club100 Member', member_id)
    public = catalogue.website_catalogue()
    with patch.object(catalogue, '_get_current_member', return_value=member):
        private = catalogue.member_catalogue()
    checks = 0
    counts = {}
    for channel, data in [('website', public), ('app', private)]:
        assert data['channel'] == channel and data['currency'] == 'INR' and data['version'] == 1
        checks += 1
        rows = data['offerings']
        keys = [(r['program']['id'], r['plan']['id']) for r in rows]
        assert len(set(keys)) == len(keys) and rows
        checks += 1
        for row in rows:
            assert set(row) == {'program','plan','published','deliveryReady','newPurchaseAvailable',
                'renewalAvailable','purchaseType','checkoutAvailable','offers'}
            assert set(row['program']) == set(row['plan']) == {'id','name','code'}
            if channel == 'website':
                assert row['published'] and row['purchaseType'] == 'new' and not row['renewalAvailable']
            elif not row['published']:
                assert row['purchaseType'] == 'renewal'
            if row['deliveryReady'] is False:
                assert not row['checkoutAvailable']
            checks += 1
            for offer in row['offers']:
                contract = pricing.resolve(row['program']['id'], row['plan']['id'], offer['durationMonths'])
                assert set(offer) == {'durationMonths','monthlyEquivalent','amountPayable'}
                assert offer['monthlyEquivalent'] == float(contract['monthly_equivalent'])
                assert offer['amountPayable'] == float(contract['amount_payable'])
                checks += 1
        counts[channel] = {'offerings': len(rows), 'durations': sum(len(r['offers']) for r in rows),
            'checkout_available': sum(r['checkoutAvailable'] for r in rows)}
    def row(data, program, plan):
        return next(r for r in data['offerings'] if r['program']['id'] == program and r['plan']['id'] == plan)
    assert row(public, 'Sports Fitness', 'Self')['deliveryReady'] is False
    assert not row(public, 'Sports Fitness', 'Self')['checkoutAvailable']
    assert row(private, 'Weight Management', 'Self')['purchaseType'] == 'renewal'
    assert not row(private, 'Weight Management', 'Self')['checkoutAvailable']  # future paid term
    checks += 4
    return {'status':'PASS','checks':checks,'database_writes':0,'catalogues':counts}
