"""MP-2G4C website price confirmation regression; no database writes."""
from types import SimpleNamespace
from unittest.mock import patch
import frappe
from club100_core.api import enrollment as e, program_pricing as p
from club100_core.referrals import payment_rewards as rewards


def run():
    checks = 0
    def check(condition, label):
        nonlocal checks
        assert condition, label
        checks += 1
    def rejects(monthly, total):
        try:
            e._website_confirmed_prices(monthly, total)
        except frappe.ValidationError:
            return True
        return False
    for monthly, total in [(None, '799'), ('799',None), ('NaN','799'), ('0','799'), ('799.001','799'), ('-1','799')]:
        check(rejects(monthly,total), 'invalid or missing reviewed price')
    confirmed = e._website_confirmed_prices('799.00','799.00')
    check(e._website_price_change(confirmed, '799', 799.0) is None, 'exact price matches')
    check(e._website_price_change(confirmed, '799', '800')['confirmation_required'], 'total mismatch')
    check(e._website_price_change(confirmed, '800', '799')['confirmation_required'], 'monthly mismatch')
    pending = SimpleNamespace(name='TEST-PENDING', monthly_equivalent=799, amount_payable=799, membership_duration_months=1, status='Registered', payment_status='Pending', get=lambda key: None)
    kwargs = dict(full_name='Website Probe',mobile='9999999999',email='probe@example.invalid',program='general-fitness',plan='group',duration_months=1,expected_monthly_equivalent='799',expected_amount_payable='799')
    with patch.object(e,'_get_program',return_value=SimpleNamespace(name='Everyday Fitness',program_name='Everyday Fitness')), \
         patch.object(e,'_get_plan',return_value=SimpleNamespace(name='Group',plan_name='Group',plan_code='group')), \
         patch.object(frappe,'get_all',return_value=[]) as lookup, \
         patch.object(p,'resolve_checkout',return_value={'monthly_equivalent':'899.00','amount_payable':'899.00'}) as resolve, \
         patch.object(p,'require_eligibility'), \
         patch.object(rewards,'reserve_website_referral',side_effect=AssertionError('unexpected reservation')) as reserve, \
         patch.object(frappe,'new_doc',side_effect=AssertionError('unexpected insertion')) as new, \
         patch.object(frappe.db,'commit',side_effect=AssertionError('unexpected commit')):
        result = e.create_pending_enrollment(**kwargs)
        check(result['confirmation_required'] and result['amount_payable']=='899.00' and 'enrollment' not in result, 'stale request returns price only')
        check(not reserve.called and not new.called, 'stale request stops before writes')
        lookup.return_value = [SimpleNamespace(name=pending.name)]
        resolve.reset_mock()
        with patch.object(frappe,'get_doc',return_value=pending):
            result = e.create_pending_enrollment(**{**kwargs,'expected_monthly_equivalent':'899','expected_amount_payable':'899'})
            check(result['confirmation_required'] and result['reused'] and 'enrollment' not in result, 'pending contract requires review if different')
            result = e.create_pending_enrollment(**kwargs)
            check(result['enrollment']==pending.name and result['reused'], 'matching pending contract resumes')
            check(not resolve.called and not new.called and not reserve.called, 'pending bypasses new pricing and writes')
    return {'status':'PASS','checks':checks,'database_writes':0}
