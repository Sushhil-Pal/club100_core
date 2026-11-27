"""MP-2G4E2B integration regression. Mock all financial writes; no gateway calls."""
from contextlib import contextmanager, nullcontext
from unittest.mock import Mock, patch
import frappe
from frappe.utils import nowdate, getdate, add_days, add_months
from club100_core.accounting import normal_accounting as normal, settlement, website_accounting
from club100_core.api import enrollment as e, program_pricing as pricing, memberships, commerce_checkout
from club100_core.wallet import checkout as wallet
from club100_core.referrals import payment_rewards
from club100_core.club100_core.doctype.club100_enrollment.club100_enrollment import Club100Enrollment


@contextmanager
def _flag(name, value):
    previous = frappe.flags.get(name)
    existed = name in frappe.flags
    frappe.flags[name] = value
    try:
        yield
    finally:
        if existed:
            frappe.flags[name] = previous
        else:
            frappe.flags.pop(name, None)

def run(enrollment_id='C100-ENR-00282'):
    checks = 0
    def check(value, label):
        nonlocal checks
        assert value, label
        checks += 1
    def reject(fn, message):
        try:
            fn()
        except (ValueError, frappe.ValidationError) as exc:
            check(message in str(exc), str(exc))
        else:
            raise AssertionError('Expected rejection: ' + message)

    # A real stored Website payment must still require explicit checkout context.
    with _flag('club100_verified_checkout_post', False), \
         _flag('club100_website_verified_post', False):
        reject(lambda: settlement._enrollment(enrollment_id), 'explicit verified checkout context')
    with _flag('club100_verified_checkout_post', True), \
         _flag('club100_website_verified_post', True):
        actual = settlement._enrollment(enrollment_id)
        check(actual.website_source == 'Website' and actual.payment_status == 'Paid', 'verified candidate admitted')
    # The scoped privilege is restored, including on an error.
    def mock_post(name, commit):
        check(name == enrollment_id and commit is False, 'settlement joins outer transaction')
        check(frappe.flags.club100_verified_checkout_post and frappe.flags.club100_website_verified_post, 'trusted scope')
        return {'invoice': 'TEST-INVOICE'}
    old_trusted = bool(getattr(frappe.flags, 'club100_verified_checkout_post', False))
    old_web = bool(getattr(frappe.flags, 'club100_website_verified_post', False))
    with patch.object(normal, '_accounting_system_user', side_effect=lambda: nullcontext()), \
         patch.object(settlement, 'post_one', side_effect=mock_post):
        check(normal.post_verified(enrollment_id, website_verified=True)['invoice'] == 'TEST-INVOICE', 'scoped posting')
    check(bool(getattr(frappe.flags, 'club100_verified_checkout_post', False)) == old_trusted and
          bool(getattr(frappe.flags, 'club100_website_verified_post', False)) == old_web, 'scope restored')

    def fake(**kwargs):
        data = dict(name='TEST-WEB', website_source='Website', pricing_model='Online Plan',
                    is_trial=0, member=None, plan='Self', program='Everyday Fitness',
                    membership_duration_months=1, payment_status='Paid', status='Registered',
                    payment_id='pay_test', payment_date=nowdate(), start_date=None, end_date=None,
                    sales_invoice=None, training_onboarding_status=None, commercial_snapshot_json='{}')
        data.update(kwargs)
        return frappe._dict(data, save=Mock())
    # Exercise actual entitlement finalizer, including member reload after posting.
    member_before = frappe._dict(name='TEST-MEMBER', status='Active', user=None,
                                 app_access_status='First Time', onboarding_status='Not Started', customer=None)
    member_after = frappe._dict(member_before, customer='TEST-CUSTOMER', contact='TEST-CONTACT')
    for code, plan in [('self','Self'), ('group','Group'), ('group-plus','Group Plus'), ('focus','Focus'), ('coach','Coach')]:
        doc = fake(plan=plan)
        def value(dt, *args, **kwargs):
            return {'Club100 Plan': code, 'Club100 Enrollment': 'TEST-INVOICE', 'Sales Invoice': 1}[dt]
        with patch.object(wallet, 'require_settled_before_finalization'), \
             patch.object(e, '_ensure_member_for_paid_enrollment', return_value=member_before), \
             patch.object(e, '_link_converted_self_trial'), \
             patch.object(payment_rewards, 'safely_record_verified_payment'), \
             patch.object(frappe.db, 'get_value', side_effect=value), \
             patch.object(frappe, 'get_doc', return_value=member_after), \
             patch.object(normal, 'post_verified', return_value={'invoice':'TEST-INVOICE'}) as post, \
             patch('club100_core.api.auth.issue_app_registration_token', return_value={'registration_token':'TEST-TOKEN'}) as token:
            result = e._finalize_paid_enrollment_doc(doc, issue_registration_token=True, website_verified=True)
            check(post.call_args.kwargs == {'website_verified':True} and doc.sales_invoice == 'TEST-INVOICE', code+' accounting')
            check(token.call_args.args[0].customer == 'TEST-CUSTOMER' and result['registration_token']=='TEST-TOKEN', code+' fresh Member links')
            if code == 'self':
                check(doc.status == 'Active' and getdate(doc.start_date)==getdate(nowdate()) and
                      getdate(doc.end_date)==getdate(add_days(add_months(getdate(nowdate()),1),-1)), 'Self dates')
            else:
                check(doc.status=='Scheduled' and doc.training_onboarding_status=='Pending' and
                      not doc.start_date and not doc.end_date, code+' deferred dates')
    # A duplicate callback or explicit legacy finalizer call must not change paid history.
    doc = fake(member='TEST-MEMBER', plan='Group', status='Active', start_date='2026-11-25', end_date='2027-11-24')
    with patch.object(wallet,'require_settled_before_finalization'), \
         patch.object(frappe,'get_doc',return_value=member_after), \
         patch.object(normal,'post_verified', side_effect=AssertionError('Unexpected historical posting')), \
         patch.object(e,'_ensure_member_for_paid_enrollment',side_effect=AssertionError('Unexpected member mutation')):
        result=e._finalize_paid_enrollment_doc(doc)
        check(not doc.save.called and doc.status=='Active' and result['start_date']=='2026-11-25', 'read-only historical replay')

    # Verified gateway orchestration: all DB mutations mocked, explicit review on failure.
    for failing in (False, True):
        doc=fake(payment_status='Pending', payment_id=None)
        def finish(d, **kwargs):
            check(kwargs.get('website_verified') is True and d.razorpay_capture_verified==1 and d.payment_status=='Paid', 'trusted verified route')
            if failing: raise ValueError('Synthetic accounting failure')
            d.sales_invoice='TEST-INVOICE'; d.status='Active'
            return {'member':'TEST-MEMBER'}
        with patch.object(frappe.db,'savepoint') as savepoint, patch.object(frappe.db,'rollback') as rollback, \
             patch.object(frappe.db,'commit') as commit, patch.object(frappe,'log_error'), \
             patch.object(wallet,'settle_verified_gateway_or_review',return_value=True), \
             patch.object(e,'_finalize_paid_enrollment_doc',side_effect=finish), \
             patch.object(normal,'_save_captured_manual_review',return_value=frappe._dict(name=doc.name)) as review:
            result=normal.finalize_verified_gateway(doc,'pay_test',register=True)
            check(savepoint.called and commit.call_count==1,'transaction boundary')
            if failing:
                check(rollback.called and review.call_args.args[:2]==(doc.name,'pay_test') and
                      result['do_not_retry_payment'] and not result['success'],'captured payment review')
            else:
                check(not rollback.called and not review.called and result['invoice']=='TEST-INVOICE' and result['success'],'successful settlement')

    # New anonymous checkout is blocked by a recorded payment in Review even after the pending reuse window.
    with patch.object(e,'_get_program',return_value=frappe._dict(name='Everyday Fitness')), \
         patch.object(e,'_get_plan',return_value=frappe._dict(name='Self')), \
         patch.object(frappe.db,'exists',return_value='TEST-REVIEW'), \
         patch.object(pricing,'resolve_checkout',side_effect=AssertionError('Unexpected pricing')), \
         patch.object(frappe,'new_doc',side_effect=AssertionError('Unexpected new order')):
        result=e.create_pending_enrollment(full_name='Website Probe', mobile='9999999999', email='probe@example.invalid',
            program='general-fitness', plan='self', duration_months=1, expected_monthly_equivalent='799',expected_amount_payable='799')
        check(result.get('do_not_retry_payment') and 'enrollment' not in result,'review blocks fresh checkout')

    # Enrollment controller protects new Website trainer terms, without rewriting legacy dates.
    with patch.object(frappe.db,'get_value',return_value='group'):
        doc=fake(plan='Group',status='Active')
        reject(lambda: Club100Enrollment.validate_training_onboarding(doc),'cannot be Active')
        doc.status='Scheduled'; doc.start_date=nowdate()
        reject(lambda: Club100Enrollment.validate_training_onboarding(doc),'cannot start')
        doc.start_date=None
        Club100Enrollment.validate_training_onboarding(doc); check(True,'unstarted trainer term valid')
        doc.status='Active';doc.commercial_snapshot_json=None;doc.start_date='2026-11-25'
        Club100Enrollment.validate_training_onboarding(doc);check(True,'historical Website dates untouched')
    # PWA membership selector includes paid Website onboarding but not arbitrary legacy Scheduled records.
    pending=frappe._dict(name='NEW',plan='Group',website_source='Website',training_onboarding_status='Pending')
    legacy=frappe._dict(name='OLD',plan='Group',website_source='Website',training_onboarding_status=None)
    with patch.object(memberships,'_active_memberships',return_value=[]), \
         patch.object(frappe,'get_all',return_value=[pending,legacy]), patch.object(frappe.db,'get_value',return_value='group'):
        check([r.name for r in memberships._visible_memberships('TEST-MEMBER')]==['NEW'],'scheduled Website membership visible')

    # Verify the common posting engine selects the Website Customer helper before
    # voucher construction. Stop at the config validation boundary.
    candidate = fake(member='TEST-MEMBER')
    def lookup(dt, key, field, **kwargs):
        if dt=='Club100 Enrollment': return candidate.member
        if dt=='Club100 Membership Accounting': return None
        raise AssertionError('Unexpected lookup: '+dt)
    with _flag('club100_verified_checkout_post', True),          _flag('club100_website_verified_post', True),          patch.object(frappe.db,'get_value',side_effect=lookup), patch.object(frappe.db,'sql'),          patch.object(settlement,'_enrollment',return_value=candidate),          patch.object(settlement,'_financial_plan',return_value=({'sources':{},'gateway':7188},[])),          patch.object(settlement,'_config',return_value={'company':'TEST-COMPANY'}),          patch.object(website_accounting,'prepare_customer',return_value='TEST-CUSTOMER') as prepare,          patch.object(settlement,'membership_item_for_enrollment',return_value='TEST-ITEM'),          patch.object(settlement,'_ready',side_effect=ValueError('Synthetic stop before voucher')) as ready,          patch.object(settlement,'_create_invoice',side_effect=AssertionError('Unexpected financial write')):
        reject(lambda: settlement.post_one(candidate.name,commit=False),'Synthetic stop before voucher')
        check(prepare.call_count==1 and ready.call_args.args[0]['customer']=='TEST-CUSTOMER','Website Customer in shared settlement')
    # Due scheduler: a posted and fully onboarded Website trainer term can start;
    # a legacy one without a commercial snapshot must not be activated.
    due=fake(member='TEST-MEMBER',name='NEW',plan='Group',status='Scheduled',
             start_date=nowdate(),end_date=add_days(getdate(nowdate()),30),cohort='TEST-COHORT',
             training_onboarding_status='Completed',sales_invoice='TEST-INVOICE')
    old=fake(member='TEST-MEMBER',name='OLD',plan='Group',status='Scheduled',
             start_date=nowdate(),end_date=due.end_date,cohort='TEST-COHORT',
             training_onboarding_status='Completed',sales_invoice='TEST-INVOICE',commercial_snapshot_json=None)
    def due_lookup(dt,key,field,**kwargs):
        if dt=='Club100 Enrollment': return 'TEST-MEMBER'
        if dt=='Club100 Plan': return 'group'
        if dt=='Club100 Membership Accounting': return frappe._dict(status='Posted',sales_invoice='TEST-INVOICE')
        if dt=='Sales Invoice': return 1 if field=='docstatus' else 0
        raise AssertionError('Unexpected lookup: '+dt)
    with patch.object(frappe,'get_all',side_effect=[['NEW','OLD'],[]]),          patch.object(frappe.db,'get_value',side_effect=due_lookup),          patch.object(frappe.db,'sql'), patch.object(frappe.db,'exists',return_value=True),          patch.object(frappe,'get_doc',side_effect=lambda dt,name: due if name=='NEW' else old):
        result=commerce_checkout.activate_due_memberships()
        check(result['processed']==1 and due.status=='Active' and due.save.call_count==1,'Website scheduled activation')
        check(old.status=='Scheduled' and not old.save.called,'legacy scheduler exclusion')
    return {'status':'PASS','checks':checks,'database_writes':0,'gateway_calls':0,
            'candidate':enrollment_id,'note':'Mocked financial operations; actual posting and recovery remain UAT.'}
