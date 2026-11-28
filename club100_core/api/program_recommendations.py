"""Read-only, member-scoped recommendations. Checkout remains authoritative."""
import frappe
from frappe.utils import getdate, nowdate
from club100_core.api.member import _get_current_member
from club100_core.api.program_catalogue import member_catalogue
from club100_core.api.recommendation_rules import age_on, goals, rank

FIELDS = ['name', 'recommended_program', 'enabled', 'priority', 'fitness_goals', 'gender', 'use_age', 'minimum_age', 'maximum_age', 'assessment_category', 'minimum_score', 'maximum_score', 'existing_program', 'recommendation_reason']


def _scores(member):
    latest = frappe.get_all('Club100 Assessment', filters={'member': member, 'status': 'Completed'}, fields=['name'], order_by='assessment_date desc, creation desc', limit_page_length=1)
    if not latest:
        return {}
    doc = frappe.get_doc('Club100 Assessment', latest[0].name)
    return {str(row.category): row.score for row in doc.category_scores if row.score is not None and row.get('metrics_scored') and row.metrics_scored > 0}


from club100_core.api.program_storefront import _build
from club100_core.api.recommendation_merge import merge


def _relations(doctype, name):
    if not name:
        return []
    doc = frappe.get_doc(doctype, name)
    return [{'programId': row.recommended_program,
             'reasons': [str(row.recommendation_message or '').strip()]}
            for row in doc.get('related_programs') or [] if row.recommended_program]


@frappe.whitelist(methods=['GET'])
def member_recommendations(program_id=None):
    member = _get_current_member()
    if member.status != 'Active' or member.onboarding_status != 'Completed':
        return {'version': 2, 'recommendations': []}
    today = getdate(nowdate())
    owned, active, plans = set(), set(), set()
    rows = frappe.get_all('Club100 Enrollment', filters={'member': member.name, 'status': ['in', ['Active', 'Scheduled', 'On Hold']]}, fields=['program', 'plan', 'status', 'payment_status', 'start_date', 'end_date'], order_by='program asc, plan asc, name asc')
    for row in rows:
        if row.payment_status not in ('Paid', 'Not Required'):
            continue
        if row.status in ('Scheduled', 'On Hold') or not row.end_date or getdate(row.end_date) >= today:
            owned.add(row.program)
        if row.status == 'Active' and row.start_date and row.end_date and getdate(row.start_date) <= today <= getdate(row.end_date):
            active.add(row.program)
            if row.plan:
                plans.add((row.program, row.plan))
    catalogue = member_catalogue()
    available = {o['program']['id'] for o in catalogue['offerings'] if o['published'] and o['checkoutAvailable'] and o['newPurchaseAvailable'] and o['purchaseType'] == 'new' and o['deliveryReady'] is not False and o['offers']}
    published = {o['program']['id'] for o in catalogue['offerings'] if o['published']}
    related, personalized = [], []
    if program_id:
        # Only published discovery pages or the member's own programs may be queried.
        if program_id not in published and program_id not in owned:
            return {'version': 2, 'recommendations': []}
        related.extend(_relations('Club100 Program', program_id))
        for plan in sorted({p for program, p in plans if program == program_id}):
            related.extend(_relations('Club100 Plan', plan))
        available.discard(program_id)
    else:
        for program in sorted(active):
            related.extend(_relations('Club100 Program', program))
        for plan in sorted({p for _, p in plans}):
            related.extend(_relations('Club100 Plan', plan))
        rules = frappe.get_all('Club100 Program Recommendation Rule', filters={'enabled': 1}, fields=FIELDS, order_by='priority desc, name asc')
        # Ignore invalid legacy rows instead of taking down the entire discovery UI.
        from club100_core.api.recommendation_rules import validate_rule
        valid = []
        for rule in rules:
            try:
                validate_rule(rule)
            except ValueError:
                continue
            valid.append(rule)
        personalized = rank(valid, goals(member.fitness_goal), age_on(member.date_of_birth, today), _scores(member.name) if any(r.assessment_category for r in valid) else {}, active, owned, available, member.get('gender'))
    results = merge(related, personalized, owned, available)
    # Reuse the existing storefront marketing and price contract; no sensitive profile data returned.
    selected = {r['programId'] for r in results}
    cards = _build({'offerings': [o for o in catalogue['offerings'] if o['program']['id'] in selected and o['published'] and o['checkoutAvailable'] and o['newPurchaseAvailable'] and o['purchaseType'] == 'new' and o['deliveryReady'] is not False and o['offers']]})['programs']
    by_id = {p['id']: p for p in cards}
    return {'version': 2, 'recommendations': [{**r, 'program': by_id[r['programId']]} for r in results if r['programId'] in by_id]}
